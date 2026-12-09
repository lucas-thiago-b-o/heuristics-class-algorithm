"""Estudo de parâmetros do ILS: força da perturbação e critério de aceitação.

Para cada instância, configuração (força, aceitação) e repetição, executa
HC3+ILS por até --iteracoes iterações e registra:
  - a melhor MQ após 0, 50, 100, 200 e 500 iterações (pontos de controle);
  - a primeira iteração em que a melhor MQ coincide com a referência
    publicada (tolerância 5,1e-6) e o tempo decorrido até ela.
Uma única execução de 500 iterações responde, assim, por todos os
orçamentos menores. O laço reproduz ils.ils() passo a passo (mesmo consumo
do gerador), sem alterar ils.py. Configurações diferentes usam a mesma
semente por repetição, portanto a mesma solução inicial HC3.
"""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import platform
import random
import secrets
import sys
import time
from datetime import datetime, timezone
from algoritmos.smc import TOL, UnsupportedWeightError, adjacency, mq, read_graph, valid
from algoritmos.ils import incremental_local_search, perturb
from executar import DEFAULT_RESULTS, SOURCE_FILES, construct, create_run_directory, select_instances
from analisar_resultados import references_for

ROOT = Path(__file__).resolve().parent
HIT = 5.1e-6
CHECKPOINTS = (0, 50, 100, 200, 500)
STRENGTHS = {"2": lambda n: 2, "3": lambda n: 3,
             "10%": lambda n: max(2, round(0.10 * n)), "20%": lambda n: max(2, round(0.20 * n))}
ACCEPTANCES = ("melhor", "melhor_ou_igual")


def traced_ils(graph, seed, iterations, strength, acceptance, reference, adj):
    """HC3 + ILS com registro dos pontos de controle e do primeiro acerto."""
    if acceptance not in ACCEPTANCES or iterations < 0:
        raise ValueError("Parâmetros do ILS inválidos")
    if strength < 1:
        raise ValueError("A perturbação deve ter força >= 1")
    rng = random.Random(seed)
    t0 = time.perf_counter_ns()
    start, _, _ = construct(graph, "HC3", rng)
    current, current_q, evaluations, _ = incremental_local_search(graph, start, "BL1", adj)
    best, best_q = current, current_q
    marks = {0: best_q}
    hit_iter = hit_ms = None
    if reference is not None and abs(best_q - reference) <= HIT:
        hit_iter, hit_ms = 0, (time.perf_counter_ns() - t0) / 1e6
    for i in range(1, iterations + 1):
        z = perturb(current if acceptance == "melhor_ou_igual" else best, strength, rng)
        candidate, candidate_q, used, _ = incremental_local_search(graph, z, "BL1", adj)
        evaluations += used
        if candidate_q > best_q + TOL:
            best, best_q = candidate, candidate_q
            if hit_iter is None and reference is not None and abs(best_q - reference) <= HIT:
                hit_iter, hit_ms = i, (time.perf_counter_ns() - t0) / 1e6
        if candidate_q >= current_q - TOL:
            current, current_q = candidate, candidate_q
        if i in CHECKPOINTS:
            marks[i] = best_q
    total_ms = (time.perf_counter_ns() - t0) / 1e6
    assert valid(graph, best) and abs(best_q - mq(graph, best)) < 1e-10
    return best, best_q, marks, hit_iter, hit_ms, total_ms, evaluations


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--instancias", nargs="*", metavar="VALOR")
    p.add_argument("--repeticoes", type=int, default=30)
    p.add_argument("--iteracoes", type=int, default=500)
    p.add_argument("--forcas", nargs="+", default=list(STRENGTHS), choices=list(STRENGTHS))
    p.add_argument("--aceitacoes", nargs="+", default=list(ACCEPTANCES), choices=ACCEPTANCES)
    p.add_argument("--semente", type=int, default=None)
    p.add_argument("--saida", type=Path, default=DEFAULT_RESULTS)
    p.add_argument("--nome")
    args = p.parse_args()
    if args.repeticoes < 1 or args.iteracoes < 0:
        p.error("Use --repeticoes >= 1 e --iteracoes >= 0")
    if len(set(args.forcas)) != len(args.forcas) or len(set(args.aceitacoes)) != len(args.aceitacoes):
        p.error("Não repita forças ou critérios de aceitação")
    graphs, excluded, instances = [], [], []
    try:
        directory, limit, available, files = select_instances(args.instancias)
        for path in files:
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            try:
                g = read_graph(path)
            except UnsupportedWeightError as error:
                excluded.append(dict(name=path.name, path=path.relative_to(directory).as_posix(),
                                     sha256=digest, reason=str(error)))
                print(f"{path.name}: excluída ({error})", file=sys.stderr, flush=True)
                continue
            graphs.append((path, g))
            instances.append(dict(name=path.name, path=path.relative_to(directory).as_posix(),
                                  n=g.n, m=len(g.edges), sha256=digest))
    except (OSError, ValueError) as error:
        p.error(f"Não foi possível selecionar ou ler as instâncias: {error}")
    if not graphs:
        p.error("Nenhuma instância compatível com o modelo não ponderado foi selecionada")
    first_seed = secrets.randbits(32) if args.semente is None else args.semente
    started = datetime.now().astimezone()
    try:
        output = create_run_directory(args.saida, "ils_parametros" + (f"_{args.nome}" if args.nome else ""),
                                      now=started)
    except (OSError, ValueError) as error:
        p.error(f"Não foi possível criar a pasta da execução: {error}")
    print(f"Resultados: {output}\nSemente inicial: {first_seed}", flush=True)
    metadata = dict(date_utc=started.astimezone(timezone.utc).isoformat(), python=sys.version,
                    platform=platform.platform(), repetitions=args.repeticoes,
                    iterations=args.iteracoes, strengths=args.forcas, acceptances=args.aceitacoes,
                    constructor="HC3", local_search="BL1 incremental", checkpoints=CHECKPOINTS,
                    first_seed=first_seed,
                    seed_source="automatic" if args.semente is None else "user",
                    source_sha256={name: hashlib.sha256((ROOT/name).read_bytes()).hexdigest()
                                   for name in (*SOURCE_FILES, 'analisar_resultados.py',
                                                'executar_parametros_ils.py', 'config/proveniencia.json')},
                    instance_selection=dict(directory=str(directory), requested_count=limit,
                                            available_count=available, selected_count=len(files),
                                            executed_count=len(graphs), excluded_count=len(excluded)),
                    excluded_instances=excluded, instances=instances)
    references = references_for(metadata)
    configs = [(f, a) for f in args.forcas for a in args.aceitacoes]
    rows = []
    for path, g in graphs:
        adj, ref = adjacency(g), references.get(path.name)
        traced_ils(g, 0, min(5, args.iteracoes), 3, "melhor", ref, adj)  # aquecimento
        for rep in range(args.repeticoes):
            seed = first_seed + rep
            for j in range(len(configs)):
                rule, acceptance = configs[(j + rep) % len(configs)]
                s = STRENGTHS[rule](g.n)
                _, q, marks, hit_iter, hit_ms, total_ms, ev = traced_ils(
                    g, seed, args.iteracoes, s, acceptance, ref, adj)
                rows.append(dict(instance=path.name, n=g.n, m=len(g.edges), strength_rule=rule,
                                 strength=s, acceptance=acceptance, seed=seed, mq=q,
                                 **{f"mq_I{c}": marks.get(c) for c in CHECKPOINTS},
                                 hit_iter=hit_iter, hit_ms=hit_ms, total_ms=total_ms,
                                 delta_evaluations=ev, reference=ref))
        print(f"{path.name}: concluída", flush=True)
    with (output/"ils-parametros-execucoes.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (output/"ils-parametros-ambiente.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(rows)} execuções gravadas em {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
