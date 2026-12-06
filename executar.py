"""Executa os três construtivos, BL1/BL2 e, por padrão, ILS e multistart."""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import os
import platform
import random
import secrets
import shutil
import statistics as st
import subprocess
import sys
import time
from datetime import datetime, timezone
from heuristics_class_algorithm.smc import TOL, canonical, read_graph, valid, mq
from heuristics_class_algorithm.ils import ils, multistart, default_strength
from analisar import references_for, gap
from resultados import DEFAULT_RESULTS, create_run_directory

ROOT = Path(__file__).resolve().parent
INSTANCE_EXTENSIONS = {"", ".txt", ".mdg", ".edges", ".edgelist", ".dat"}
SUPPORT_FILES = {"readme", "readme.txt", "leia-me", "leia-me.txt", "license", "licence",
                 "license.txt", "licence.txt", "sha256sums", "checksums", "manifest"}
ILS_METHODS = ("HC2+ILS", "HC3+ILS", "MS-HC3")
SOURCE_FILES = (
    "heuristics_class_algorithm/__init__.py",
    "heuristics_class_algorithm/smc.py",
    "heuristics_class_algorithm/hc1.py",
    "heuristics_class_algorithm/hc2.py",
    "heuristics_class_algorithm/hc3.py",
    "heuristics_class_algorithm/bl1.py",
    "heuristics_class_algorithm/bl2.py",
    "heuristics_class_algorithm/ils.py",
    "executar.py",
    "analisar.py",
    "resultados.py",
    "executar.ps1",
    "proveniencia.json",
)


def insert_modules(graph, order, rng, *, random_destination=False):
    """Insere cada módulo uma vez, com destino aleatório ou guloso por MQ parcial."""
    remaining = list(order)
    labels = [-1] * graph.n
    k, evaluations = 0, 0
    for _ in range(graph.n):
        v = remaining.pop(0)
        if random_destination:
            chosen = rng.randrange(k + 1)
        else:
            # Novo primeiro para preservar o desempate dos construtivos.
            chosen, best = k, float("-inf")
            for c in [k] + list(range(k)):
                labels[v] = c
                value = mq(graph, labels, partial=True)
                evaluations += 1
                if value > best + TOL:
                    chosen, best = c, value
        labels[v] = chosen
        if chosen == k:
            k += 1
    labels = canonical(labels)
    return labels, mq(graph, labels), evaluations + 1


def construct(graph, method, rng):
    """Chama o módulo de HC1, HC2 ou HC3, mantendo a interface dos experimentos."""
    if method == "HC1":
        from heuristics_class_algorithm.hc1 import construct as constructor
    elif method == "HC2":
        from heuristics_class_algorithm.hc2 import construct as constructor
    elif method == "HC3":
        from heuristics_class_algorithm.hc3 import construct as constructor
    else:
        raise ValueError("Método desconhecido")
    return constructor(graph, rng, insert_modules)


def local_search(graph, initial, policy):
    """Encaminha a busca integral ao módulo de BL1 ou BL2."""
    if policy == "BL1":
        from heuristics_class_algorithm.bl1 import local_search as search
    elif policy == "BL2":
        from heuristics_class_algorithm.bl2 import local_search as search
    else:
        raise ValueError("Busca ou partição inicial inválida")
    return search(graph, initial)


def select_instances(arguments):
    """Sem caminho explícito, usa sempre a pasta instances/ do repositório."""
    default_directory = ROOT / "instances"
    directory, limit = default_directory, None
    if arguments is not None:
        if len(arguments) > 2:
            raise ValueError("Use --instancias [quantidade] [diretório]")
        if arguments:
            try:
                limit = int(arguments[0])
            except ValueError:
                if len(arguments) != 1:
                    raise ValueError("Informe a quantidade inteira antes do diretório")
                directory = Path(arguments[0]) if arguments[0] else default_directory
            else:
                if limit < 1:
                    raise ValueError("A quantidade de instâncias deve ser maior que zero")
                if len(arguments) == 2:
                    directory = Path(arguments[1]) if arguments[1] else default_directory
    def candidates(folder):
        return sorted((f for f in folder.iterdir()
                       if f.is_file() and not f.name.startswith(".")
                       and f.name.casefold() not in SUPPORT_FILES
                       and f.suffix.lower() in INSTANCE_EXTENSIONS),
                      key=lambda f: (f.name.casefold(), f.name))
    directory = directory.expanduser().resolve()
    files = candidates(directory)
    if not files:
        raise ValueError(f"Nenhuma instância encontrada em {directory}. "
                         "Use arquivos sem extensão ou .txt, .mdg, .edges, .edgelist, .dat")
    available = len(files)
    if limit is not None:
        files = files[:limit]
    return directory, limit, available, files


def optional_read(path):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return None


def launch_windows(argv):
    """Executa o lançador PowerShell com o mesmo interpretador Python."""
    if platform.system() != "Windows":
        raise ValueError("A opção -w é para Windows; no Linux execute sem -w")
    powershell = shutil.which("powershell.exe") or shutil.which("pwsh.exe")
    if not powershell:
        raise ValueError("PowerShell não encontrado; execute sem -w para usar Python diretamente")
    forwarded = [arg for arg in argv if arg not in ("-w", "--windows")]
    env = os.environ.copy()
    env["SMC_PYTHON_EXECUTABLE"] = sys.executable
    command = [powershell, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
               "-File", str(ROOT / "executar.ps1"), *forwarded]
    # A política se aplica apenas a este processo filho, sem mudar a configuração do sistema.
    return subprocess.run(command, env=env, check=False).returncode


def run_ils_method(graph, method, seed, iterations, strength, acceptance):
    """Mede uma execução de ILS ou multistart, incluindo a construção."""
    rng = random.Random(seed)
    t = time.perf_counter_ns()
    if method == "MS-HC3":
        labels, quality, stats = multistart(graph, rng, iterations + 1, construct)
        history = None
    else:
        start, _, _ = construct(graph, method.split("+")[0], rng)
        labels, quality, stats, history = ils(graph, start, rng, iterations, strength, acceptance)
    elapsed = (time.perf_counter_ns() - t) / 1e6
    assert valid(graph, labels) and abs(quality - mq(graph, labels)) < 1e-10
    return labels, quality, stats, history, elapsed


def run_ils_experiments(graphs, args, first_seed, output, metadata):
    """Grava as comparações ILS na mesma pasta e com a mesma semente da rodada."""
    ils_metadata = dict(metadata, iterations=args.iteracoes,
                        strength=args.forca or "10% de n, mínimo 2",
                        acceptance=args.aceitacao, local_search="BL1 incremental")
    references = references_for(ils_metadata)
    rows, parts, summary = [], [], []
    for path, graph in graphs:
        strength = args.forca or default_strength(graph.n)
        reference = references.get(path.name)
        run_ils_method(graph, "HC3+ILS", 0, min(args.iteracoes, 5), strength, args.aceitacao)
        for rep in range(args.repeticoes):
            seed = first_seed + rep
            for method in ILS_METHODS[rep % 3:] + ILS_METHODS[:rep % 3]:
                labels, quality, stats, history, ms = run_ils_method(
                    graph, method, seed, args.iteracoes, strength, args.aceitacao)
                row = dict(instance=path.name, method=method, seed=seed, mq=quality, ms=ms,
                           k=len(set(labels)), local_searches=stats["local_searches"],
                           delta_evaluations=stats["delta_evaluations"],
                           accepted=stats.get("accepted", ""),
                           improvements=stats.get("improvements", ""),
                           gap=gap(reference, quality))
                rows.append(row)
                parts.append(dict(**row, labels=labels, history=history))
        for method in ILS_METHODS:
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
        print(f"{path.name}: ILS e multistart concluídos", flush=True)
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
    (output/"ils-ambiente.json").write_text(json.dumps(ils_metadata, ensure_ascii=False, indent=2),
                                            encoding="utf-8")
    print(f"{len(rows)} execuções de ILS/multistart gravadas em {output}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--instancias", nargs="*", metavar="VALOR",
                   help='[quantidade] [diretório], em ordem alfabética; sem caminho explícito '
                        'usa a pasta instances/ do repositório')
    p.add_argument("--saida", type=Path, default=DEFAULT_RESULTS,
                   help="diretório base das execuções (padrão: results/)")
    p.add_argument("--nome", help="nome opcional acrescentado à pasta desta execução")
    p.add_argument("-w", "--windows", action="store_true",
                   help="no Windows, usa o lançador executar.ps1")
    p.add_argument("--repeticoes", type=int, default=30)
    p.add_argument("--sem-buscas-locais", dest="buscas_locais", action="store_false",
                   help="executa somente os construtivos, sem BL1, BL2 ou ILS")
    p.add_argument("--sem-ils", action="store_true",
                   help="omite ILS e multistart; mantém os construtivos e as buscas locais")
    p.add_argument("--iteracoes", type=int, default=200,
                   help="ciclos de perturbação + busca local no ILS (padrão: 200)")
    p.add_argument("--forca", type=int, default=None,
                   help="realocações por perturbação (padrão: 10%% de n, mínimo 2)")
    p.add_argument("--aceitacao", choices=["melhor_ou_igual", "melhor"], default="melhor_ou_igual")
    p.set_defaults(buscas_locais=True)
    args = p.parse_args()
    if args.windows:
        try:
            return launch_windows(sys.argv[1:])
        except ValueError as error:
            p.error(str(error))
    if args.repeticoes < 2:
        p.error("Use pelo menos 2 repetições")
    if args.iteracoes < 0 or (args.forca is not None and args.forca < 1):
        p.error("Use iterações >= 0 e força >= 1")
    ils_enabled = args.buscas_locais and not args.sem_ils
    try:
        instance_directory, instance_limit, available_instances, files = select_instances(args.instancias)
    except (OSError, ValueError) as error:
        p.error(f"Não foi possível selecionar as instâncias: {error}")
    first_seed = secrets.randbits(32)
    started = datetime.now().astimezone()
    output_base = args.saida.expanduser().resolve()
    try:
        output = create_run_directory(output_base, args.nome, now=started)
    except (OSError, ValueError) as error:
        p.error(f"Não foi possível criar a pasta da execução: {error}")
    print(f"Resultados desta execução: {output}", flush=True)
    print(f"Semente inicial: {first_seed}", flush=True)
    print(f"Instâncias selecionadas: {len(files)} de {available_instances} em {instance_directory}",
          flush=True)
    metadata = dict(date_utc=started.astimezone(timezone.utc).isoformat(),
                    date_local=started.isoformat(), run_name=args.nome, run_id=output.name,
                    output_base=str(output_base), output_directory=str(output), python=sys.version,
                    platform=platform.platform(), processor=platform.processor(),
                    cpu_model=next((l.split(":", 1)[1].strip() for l in (optional_read('/proc/cpuinfo') or '').splitlines() if l.startswith('model name')), None),
                    logical_cpus=os.cpu_count(), cpu_quota=optional_read('/sys/fs/cgroup/cpu.max'),
                    memory_limit_bytes=optional_read('/sys/fs/cgroup/memory.max'),
                    clock=time.get_clock_info('perf_counter')._asdict() if hasattr(time.get_clock_info('perf_counter'), '_asdict') else str(time.get_clock_info('perf_counter')),
                    repetitions=args.repeticoes, first_seed=first_seed,
                    seed_source="automatic",
                    hc3_order="uniform_random_permutation",
                    local_searches=args.buscas_locais,
                    ils_enabled=ils_enabled,
                    ils_configuration=dict(iterations=args.iteracoes,
                                           strength=args.forca or "10% de n, mínimo 2",
                                           acceptance=args.aceitacao),
                    instance_selection=dict(directory=str(instance_directory),
                                            requested_count=instance_limit,
                                            available_count=available_instances,
                                            selected_count=len(files), order="name_casefold"),
                    source_sha256={f.relative_to(ROOT).as_posix(): hashlib.sha256(f.read_bytes()).hexdigest()
                                   for f in (ROOT/name for name in SOURCE_FILES)},
                    instances=[])
    rows, parts, summary = [], [], []
    graphs = []
    methods = ['HC1', 'HC2', 'HC3']
    for path in files:
        graph = read_graph(path)
        graphs.append((path, graph))
        metadata['instances'].append(dict(name=path.name, n=graph.n, m=len(graph.edges),
            loops_removed=graph.loops_removed, duplicates_removed=graph.duplicates_removed,
            names=graph.names, sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
        for h in methods:
            start_labels, _, _ = construct(graph, h, random.Random(0))
            if args.buscas_locais:
                for bl in ['BL1', 'BL2']:
                    local_search(graph, start_labels, bl)
        for rep in range(args.repeticoes):
            order = methods[rep % 3:] + methods[:rep % 3]
            for h in order:
                seed = first_seed + rep
                rng = random.Random(seed)
                t = time.perf_counter_ns()
                labels, value, evaluations = construct(graph, h, rng)
                elapsed = (time.perf_counter_ns() - t) / 1e6
                assert valid(graph, labels) and abs(value - mq(graph, labels)) < 1e-10
                row = dict(instance=path.name, method=h, seed=seed, mq=value,
                           ms=elapsed, evaluations=evaluations, k=len(set(labels)), moves=0)
                rows.append(row)
                parts.append(dict(**row, labels=labels))
                if args.buscas_locais:
                    # BL1 e BL2 recebem a MESMA partição; nunca encadeadas.
                    for bl in (['BL1', 'BL2'] if rep % 2 == 0 else ['BL2', 'BL1']):
                        t = time.perf_counter_ns()
                        result, final, counts, trace = local_search(graph, labels, bl)
                        elapsed_bl = (time.perf_counter_ns() - t) / 1e6
                        assert valid(graph, result) and final >= value - 1e-10
                        row_bl = dict(instance=path.name, method=h+'+'+bl, seed=seed, mq=final,
                                      ms=elapsed_bl, evaluations=counts, k=len(set(result)), moves=len(trace)-1)
                        rows.append(row_bl)
                        parts.append(dict(**row_bl, labels=result, trace=trace))
        for method in sorted({r['method'] for r in rows if r['instance']==path.name}):
            rs = [r for r in rows if r['instance']==path.name and r['method']==method]
            values = [r['mq'] for r in rs]
            summary.append(dict(instance=path.name, method=method, n=graph.n, m=len(graph.edges),
                mean=st.mean(values), sd=st.stdev(values), median=st.median(values),
                best=max(values), worst=min(values), median_ms=st.median(r['ms'] for r in rs),
                mean_evaluations=st.mean(r['evaluations'] for r in rs),
                distinct_partitions=len({tuple(r['labels']) for r in parts if r['instance']==path.name and r['method']==method})))
        print(f"{path.name}: {graph.n} módulos, {len(graph.edges)} arcos concluído", flush=True)
    if ils_enabled:
        run_ils_experiments(graphs, args, first_seed, output, metadata)
    for name, data in [('execucoes.csv', rows), ('resumo.csv', summary)]:
        with (output/name).open('w', newline='', encoding='utf-8') as f:
            writer=csv.DictWriter(f, fieldnames=list(data[0]));writer.writeheader();writer.writerows(data)
    (output/'particoes.json').write_text(json.dumps(parts, ensure_ascii=False, indent=2), encoding='utf-8')
    (output/'ambiente.json').write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f"{len(rows)} medições gravadas em {output}")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
