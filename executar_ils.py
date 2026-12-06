"""Experimento do ILS: HC2+ILS e HC3+ILS contra multistart com o mesmo orçamento.

Cada método usa iteracoes + 1 buscas locais (BL1 incremental) por repetição:
  HC2+ILS  construção HC2, busca local e `iteracoes` ciclos perturbação + busca;
  HC3+ILS  idem, partindo de HC3;
  MS-HC3   multistart: iteracoes + 1 construções HC3 seguidas de busca local.
O tempo medido inclui construção e busca. Os arquivos têm prefixo ils- para
não interferirem na seleção automática de analisar.py.
"""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import platform
import random
import secrets
import statistics as st
import sys
import time
from datetime import datetime, timezone
from smc import read_graph, construct, mq, valid
from ils import ils, multistart, default_strength
from executar import select_instances
from analisar import references_for, gap
from resultados import DEFAULT_RESULTS, create_run_directory

ROOT = Path(__file__).resolve().parent
METHODS = ("HC2+ILS", "HC3+ILS", "MS-HC3")


def run_method(graph, method, seed, iterations, strength, acceptance):
    rng = random.Random(seed)
    t = time.perf_counter_ns()
    if method == "MS-HC3":
        labels, quality, stats = multistart(graph, rng, iterations + 1)
        history = None
    else:
        start, _, _ = construct(graph, method.split("+")[0], rng)
        labels, quality, stats, history = ils(graph, start, rng, iterations, strength, acceptance)
    elapsed = (time.perf_counter_ns() - t) / 1e6
    assert valid(graph, labels) and abs(quality - mq(graph, labels)) < 1e-10
    return labels, quality, stats, history, elapsed


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--instancias", nargs="*", metavar="VALOR",
                   help="[quantidade] [diretório], como em executar.py")
    p.add_argument("--repeticoes", type=int, default=30)
    p.add_argument("--iteracoes", type=int, default=200,
                   help="ciclos de perturbação + busca local por execução (padrão: 200)")
    p.add_argument("--forca", type=int, default=None,
                   help="realocações por perturbação (padrão: 10%% dos módulos, mínimo 2)")
    p.add_argument("--aceitacao", choices=["melhor_ou_igual", "melhor"], default="melhor_ou_igual")
    p.add_argument("--semente", type=int, default=None,
                   help="semente inicial para reproduzir uma rodada (padrão: sorteio automático)")
    p.add_argument("--saida", type=Path, default=DEFAULT_RESULTS)
    p.add_argument("--nome")
    args = p.parse_args()
    if args.repeticoes < 2 or args.iteracoes < 0 or (args.forca is not None and args.forca < 1):
        p.error("Use repetições >= 2, iterações >= 0 e força >= 1")
    try:
        directory, limit, available, files = select_instances(args.instancias)
    except (OSError, ValueError) as error:
        p.error(f"Não foi possível selecionar as instâncias: {error}")
    first_seed = secrets.randbits(32) if args.semente is None else args.semente
    started = datetime.now().astimezone()
    output = create_run_directory(args.saida, "ils" + (f"_{args.nome}" if args.nome else ""),
                                  now=started)
    print(f"Resultados: {output}\nSemente inicial: {first_seed}", flush=True)
    metadata = dict(date_utc=started.astimezone(timezone.utc).isoformat(), python=sys.version,
                    platform=platform.platform(), repetitions=args.repeticoes,
                    iterations=args.iteracoes, strength=args.forca or "10% de n, mínimo 2",
                    acceptance=args.aceitacao, local_search="BL1 incremental",
                    first_seed=first_seed,
                    seed_source="automatic" if args.semente is None else "user",
                    instance_selection=dict(directory=str(directory), requested_count=limit,
                                            available_count=available, selected_count=len(files)),
                    source_sha256={f.name: hashlib.sha256(f.read_bytes()).hexdigest()
                                   for f in (ROOT/'smc.py', ROOT/'ils.py', ROOT/'executar_ils.py')},
                    instances=[])
    graphs = []
    for path in files:
        graph = read_graph(path)
        graphs.append((path, graph))
        metadata["instances"].append(dict(name=path.name, n=graph.n, m=len(graph.edges),
                                          sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    references = references_for(metadata)
    rows, parts, summary = [], [], []
    for path, graph in graphs:
        strength = args.forca or default_strength(graph.n)
        reference = references.get(path.name)
        run_method(graph, "HC3+ILS", 0, min(args.iteracoes, 5), strength, args.aceitacao)  # aquecimento
        for rep in range(args.repeticoes):
            seed = first_seed + rep
            for method in METHODS[rep % 3:] + METHODS[:rep % 3]:
                labels, quality, stats, history, ms = run_method(
                    graph, method, seed, args.iteracoes, strength, args.aceitacao)
                row = dict(instance=path.name, method=method, seed=seed, mq=quality, ms=ms,
                           k=len(set(labels)), local_searches=stats["local_searches"],
                           delta_evaluations=stats["delta_evaluations"],
                           accepted=stats.get("accepted", ""),
                           improvements=stats.get("improvements", ""),
                           gap=gap(reference, quality))
                rows.append(row)
                parts.append(dict(**row, labels=labels, history=history))
        for method in METHODS:
            rs = [r for r in rows if r["instance"] == path.name and r["method"] == method]
            values = [r["mq"] for r in rs]
            summary.append(dict(instance=path.name, method=method, n=graph.n, m=len(graph.edges),
                                strength=strength, mean=st.mean(values), sd=st.stdev(values),
                                best=max(values), worst=min(values),
                                median_ms=st.median(r["ms"] for r in rs), reference=reference,
                                hits=None if reference is None else
                                sum(abs(v - reference) <= 5.1e-6 for v in values),
                                mean_gap=None if reference is None else st.mean(r["gap"] for r in rs),
                                best_gap=gap(reference, max(values))))
        print(f"{path.name}: concluída", flush=True)
        for s in summary[-3:]:
            hits = "n/d" if s["hits"] is None else f"{s['hits']}/{args.repeticoes}"
            g = "n/d" if s["best_gap"] is None else f"{s['best_gap']:.2f}%"
            print(f"  {s['method']:8s} MQ média={s['mean']:.4f} DP={s['sd']:.4f} "
                  f"melhor={s['best']:.4f} gap melhor={g} acertos={hits} "
                  f"mediana={s['median_ms']:.1f} ms", flush=True)
    for name, data in [("ils-execucoes.csv", rows), ("ils-resumo.csv", summary)]:
        with (output/name).open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(data[0]))
            writer.writeheader()
            writer.writerows(data)
    (output/"ils-particoes.json").write_text(json.dumps(parts, ensure_ascii=False), encoding="utf-8")
    (output/"ils-ambiente.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2),
                                            encoding="utf-8")
    print(f"{len(rows)} execuções gravadas em {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
