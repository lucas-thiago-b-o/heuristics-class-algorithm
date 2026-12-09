"""Executa os três construtivos, BL1/BL2 e, por padrão, ILS e multistart."""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import os
import platform
import random
import re
import unicodedata
import secrets
import statistics as st
import sys
import time
from datetime import datetime, timezone
from algoritmos.smc import TOL, UnsupportedWeightError, canonical, read_graph, valid, mq
from algoritmos.ils import ils, multistart, default_strength

ROOT = Path(__file__).resolve().parent
INSTANCE_EXTENSIONS = {"", ".txt", ".mdg", ".edges", ".edgelist", ".dat"}
SUPPORT_FILES = {"readme", "readme.txt", "leia-me", "leia-me.txt", "license", "licence",
                 "license.txt", "licence.txt", "sha256sums", "checksums", "manifest"}
ILS_METHODS = ("HC2+ILS", "HC3+ILS", "MS-HC3")
SOURCE_FILES = (
    "algoritmos/__init__.py",
    "algoritmos/smc.py",
    "algoritmos/hc1.py",
    "algoritmos/hc2.py",
    "algoritmos/hc3.py",
    "algoritmos/bl1.py",
    "algoritmos/bl2.py",
    "algoritmos/ils.py",
    "executar.py",
)


DEFAULT_RESULTS = ROOT / "results"
RESULT_FILES = ("execucoes.csv", "resumo.csv", "particoes.json", "ambiente.json")


def format_duration(milliseconds):
    """Formata o tempo medido em ms usando a maior unidade apropriada."""
    for unit, scale in (("d", 86_400_000), ("h", 3_600_000), ("m", 60_000),
                        ("s", 1_000), ("ms", 1)):
        if milliseconds >= scale or unit == "ms":
            return f"{milliseconds / scale:.2f}{unit}"


def summarize_console_method(rows, construction_times=None):
    """MQ e tempo médios; BL inclui sua construção, sem alterar os CSVs."""
    times = []
    for row in rows:
        elapsed = row["ms"]
        if construction_times is not None and "+BL" in row["method"]:
            elapsed += construction_times[(row["method"].split("+")[0], row["seed"])]
        times.append(elapsed)
    return dict(method=rows[0]["method"],
                mean_mq=st.mean(row["mq"] for row in rows),
                best_mq=max(row["mq"] for row in rows),
                mean_ms=st.mean(times))


def mq_percentage_change(current_mq, previous_mq):
    """Variação entre médias consecutivas; sem referência ou com zero é indefinida."""
    if previous_mq is None or previous_mq == 0:
        return None
    return 100 * (current_mq - previous_mq) / abs(previous_mq)


def format_percentage(change):
    if change is None:
        return "n/d"
    # Evita apresentar uma diferença que arredonda para zero como piora.
    return f"{0.0 if round(change, 2) == 0 else change:+.2f}%"


def print_method_result(method, rows, construction_times=None, *, previous_mq=None):
    result = summarize_console_method(rows, construction_times)
    result["previous_mean_mq"] = previous_mq
    result["change_percent"] = mq_percentage_change(result["mean_mq"], previous_mq)
    label = method.replace("+", " + ")
    variation = ("" if previous_mq is None else
                 f" {format_percentage(result['change_percent'])}")
    print(f"MQ {label}: {result['mean_mq']:.4f} {format_duration(result['mean_ms'])}{variation}",
          flush=True)
    return result


def final_instance_result(rows):
    """Melhor MQ observada e tempo total médio de uma repetição da instância."""
    best = max(rows, key=lambda row: row["mq"])
    total_times, best_qualities = {}, {}
    for row in rows:
        seed = row["seed"]
        total_times[seed] = total_times.get(seed, 0.0) + row["ms"]
        best_qualities[seed] = max(best_qualities.get(seed, float("-inf")), row["mq"])
    return dict(best_mq=best["mq"], method=best["method"], seed=best["seed"],
                mean_mq=st.mean(best_qualities.values()),
                mean_ms=st.mean(total_times.values()))


def platform_prefix(system=None):
    system = platform.system() if system is None else system
    return {"Windows": "win", "Linux": "lnx", "Darwin": "mac"}.get(system, "other")


def name_for_path(name):
    if name is None:
        return ""
    text = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    text = re.sub(r"[^A-Za-z0-9_-]+", "-", text).strip("-_")[:80]
    if not text:
        raise ValueError("--nome deve conter ao menos uma letra ou um número")
    return text


def create_run_directory(base=DEFAULT_RESULTS, name=None, *, now=None, system=None):
    """Reserva uma pasta nova; nunca reutiliza uma pasta de execução existente."""
    base = Path(base).expanduser().resolve()
    now = datetime.now().astimezone() if now is None else now
    label = name_for_path(name)
    stem = f"{platform_prefix(system)}_{now:%Y%m%d%H%M}"
    if label:
        stem += "_" + label
    base.mkdir(parents=True, exist_ok=True)
    number = 1
    while True:
        directory = base / (stem if number == 1 else f"{stem}_{number:02d}")
        try:
            directory.mkdir()
            return directory
        except FileExistsError:
            number += 1


def find_results_directory(path=DEFAULT_RESULTS):
    """Aceita uma execução explícita ou busca a mais recente, sem os arquivos publicados."""
    path = Path(path).expanduser().resolve()
    if all((path / name).is_file() for name in RESULT_FILES):
        return path
    if not path.is_dir():
        raise ValueError(f"Diretório de resultados inexistente: {path}")
    candidates = [d for d in path.iterdir() if d.is_dir()
                  and not d.name.startswith("resultados-")
                  and all((d / name).is_file() for name in RESULT_FILES)]
    if not candidates:
        raise ValueError(f"Nenhuma execução concluída encontrada em {path}. "
                         "Para analisar dados publicados em resultados-*, "
                         "informe a pasta da rodada em --resultados.")
    return max(candidates, key=lambda d: ((d / "ambiente.json").stat().st_mtime_ns, d.name))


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
        from algoritmos.hc1 import construct as constructor
    elif method == "HC2":
        from algoritmos.hc2 import construct as constructor
    elif method == "HC3":
        from algoritmos.hc3 import construct as constructor
    else:
        raise ValueError("Método desconhecido")
    return constructor(graph, rng, insert_modules)


def local_search(graph, initial, policy):
    """Encaminha a busca integral ao módulo de BL1 ou BL2."""
    if policy == "BL1":
        from algoritmos.bl1 import local_search as search
    elif policy == "BL2":
        from algoritmos.bl2 import local_search as search
    else:
        raise ValueError("Busca ou partição inicial inválida")
    return search(graph, initial)


def select_instances(arguments):
    """Seleciona arquivos recursivamente; sem caminho, usa instancias/."""
    default_directory = ROOT / "instancias"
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
        return sorted((f for f in folder.rglob("*")
                       if f.is_file() and not any(part.startswith(".")
                                                  for part in f.relative_to(folder).parts)
                       and f.name.casefold() not in SUPPORT_FILES
                       and (f.suffix.lower() in INSTANCE_EXTENSIONS
                            or re.fullmatch(r"\.\d[A-Za-z0-9]*", f.suffix))),
                      key=lambda f: (f.name.casefold(), f.name,
                                     f.relative_to(folder).as_posix()))
    directory = directory.expanduser().resolve()
    files = candidates(directory)
    if not files:
        raise ValueError(f"Nenhuma instância encontrada em {directory}. "
                         "Use arquivos sem extensão ou .txt, .mdg, .edges, .edgelist, .dat")
    names = set()
    for path in files:
        if path.name in names:
            raise ValueError(f"Nome de instância duplicado nas subpastas: {path.name}. "
                             "Use nomes únicos ou selecione uma subpasta.")
        names.add(path.name)
    available = len(files)
    if limit is not None:
        files = files[:limit]
    return directory, limit, available, files


def optional_read(path):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return None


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


def run_ils_experiments(graphs, args, first_seed):
    """Coleta medições ILS/multistart, sem misturar gravação e console."""
    rows, parts, summary = [], [], []
    for path, graph in graphs:
        strength = args.forca or default_strength(graph.n)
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
                           improvements=stats.get("improvements", ""))
                rows.append(row)
                parts.append(dict(**row, labels=labels, history=history))
        for method in ILS_METHODS:
            rs = [r for r in rows if r["instance"] == path.name and r["method"] == method]
            values = [r["mq"] for r in rs]
            summary.append(dict(instance=path.name, method=method, n=graph.n, m=len(graph.edges),
                                strength=strength, mean=st.mean(values), sd=st.stdev(values),
                                best=max(values), worst=min(values),
                                median_ms=st.median(r["ms"] for r in rs)))
    return rows, parts, summary


def write_ils_results(output, rows, parts, summary, args, metadata):
    """Preserva os arquivos e as estatísticas completas da etapa ILS."""
    ils_metadata = dict(metadata, iterations=args.iteracoes,
                        strength=args.forca or "10% de n, mínimo 2",
                        acceptance=args.aceitacao, local_search="BL1 incremental")
    for name, data in [("ils-execucoes.csv", rows), ("ils-resumo.csv", summary)]:
        with (output/name).open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(data[0]))
            writer.writeheader()
            writer.writerows(data)
    (output/"ils-particoes.json").write_text(json.dumps(parts, ensure_ascii=False), encoding="utf-8")
    (output/"ils-ambiente.json").write_text(json.dumps(ils_metadata, ensure_ascii=False, indent=2),
                                            encoding="utf-8")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--instancias", nargs="*", metavar="VALOR",
                   help='[quantidade] [diretório], em ordem alfabética; sem caminho explícito '
                        'usa instancias/ e suas subpastas no repositório')
    p.add_argument("--saida", type=Path, default=DEFAULT_RESULTS,
                   help="diretório base das execuções (padrão: results/)")
    p.add_argument("--nome", help="nome opcional acrescentado à pasta desta execução")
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
    if args.repeticoes < 2:
        p.error("Use pelo menos 2 repetições")
    if args.iteracoes < 0 or (args.forca is not None and args.forca < 1):
        p.error("Use iterações >= 0 e força >= 1")
    ils_enabled = args.buscas_locais and not args.sem_ils
    try:
        instance_directory, instance_limit, available_instances, files = select_instances(args.instancias)
    except (OSError, ValueError) as error:
        p.error(f"Não foi possível selecionar as instâncias: {error}")
    # Leitura antes de criar saídas ou medir: pesos não são descartados/conversos.
    graphs, excluded = [], []
    try:
        for path in files:
            try:
                graphs.append((path, read_graph(path)))
            except UnsupportedWeightError as error:
                excluded.append(dict(name=path.name,
                                     path=path.relative_to(instance_directory).as_posix(),
                                     sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                                     reason=str(error)))
                print(f"AVISO: {path.name} não executada: contém pesos não unitários.",
                      file=sys.stderr, flush=True)
    except (OSError, ValueError) as error:
        p.error(f"Não foi possível ler a instância: {error}")
    if not graphs:
        p.error("Nenhuma instância compatível com o modelo não ponderado foi selecionada")
    first_seed = secrets.randbits(32)
    started = datetime.now().astimezone()
    output_base = args.saida.expanduser().resolve()
    try:
        output = create_run_directory(output_base, args.nome, now=started)
    except (OSError, ValueError) as error:
        p.error(f"Não foi possível criar a pasta da execução: {error}")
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
                                            selected_count=len(files), executed_count=len(graphs),
                                            excluded_count=len(excluded), order="name_casefold"),
                    excluded_instances=excluded,
                    source_sha256={f.relative_to(ROOT).as_posix(): hashlib.sha256(f.read_bytes()).hexdigest()
                                   for f in (ROOT/name for name in SOURCE_FILES)},
                    console_summary=dict(method_mq="mean", method_time="mean",
                                         percentage_reference="previous_displayed_method_mean_mq",
                                         local_search_time="construction_plus_search",
                                         final_mq="best_observed",
                                         final_time="mean_total_per_repetition",
                                         instances=[]),
                    instances=[])
    rows, parts, summary = [], [], []
    ils_rows, ils_parts, ils_summary = [], [], []
    methods = ['HC1', 'HC2', 'HC3']
    for path, graph in graphs:
        print(f"{path.name}: {graph.n} módulos, {len(graph.edges)} dependências", flush=True)
        instance_start = len(rows)
        metadata['instances'].append(dict(name=path.name,
            path=path.relative_to(instance_directory).as_posix(), n=graph.n, m=len(graph.edges),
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
        instance_rows = rows[instance_start:]
        construction_times = {(row['method'], row['seed']): row['ms']
                              for row in instance_rows if row['method'] in methods}
        console_methods = []
        previous_mq = None
        for method in methods:
            displayed = [method]
            if args.buscas_locais:
                displayed.extend([method + '+BL1', method + '+BL2'])
            for displayed_method in displayed:
                measured = [row for row in instance_rows if row['method'] == displayed_method]
                result = print_method_result(displayed_method, measured, construction_times,
                                             previous_mq=previous_mq)
                console_methods.append(result)
                previous_mq = result['mean_mq']
        instance_ils_rows = []
        if ils_enabled:
            instance_ils_rows, instance_ils_parts, instance_ils_summary = run_ils_experiments(
                [(path, graph)], args, first_seed)
            ils_rows.extend(instance_ils_rows)
            ils_parts.extend(instance_ils_parts)
            ils_summary.extend(instance_ils_summary)
            for method in ILS_METHODS:
                measured = [row for row in instance_ils_rows if row['method'] == method]
                result = print_method_result(method, measured, previous_mq=previous_mq)
                console_methods.append(result)
                previous_mq = result['mean_mq']
        final = final_instance_result(instance_rows + instance_ils_rows)
        metadata['console_summary']['instances'].append(
            dict(instance=path.name, methods=console_methods, final=final))
        print(f"\nFinal MQ: {final['best_mq']:.4f} {format_duration(final['mean_ms'])}\n",
              flush=True)
    if ils_enabled:
        write_ils_results(output, ils_rows, ils_parts, ils_summary, args, metadata)
    for name, data in [('execucoes.csv', rows), ('resumo.csv', summary)]:
        with (output/name).open('w', newline='', encoding='utf-8') as f:
            writer=csv.DictWriter(f, fieldnames=list(data[0]));writer.writeheader();writer.writerows(data)
    (output/'particoes.json').write_text(json.dumps(parts, ensure_ascii=False, indent=2), encoding='utf-8')
    (output/'ambiente.json').write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding='utf-8')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
