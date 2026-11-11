"""Executa construções e, por padrão, ambas as buscas para cada início."""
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
from smc import read_graph, construct, local_search, valid, mq
from resultados import DEFAULT_RESULTS, create_run_directory

ROOT = Path(__file__).resolve().parent
INSTANCE_EXTENSIONS = {"", ".txt", ".mdg", ".edges", ".edgelist", ".dat"}
SUPPORT_FILES = {"readme", "readme.txt", "leia-me", "leia-me.txt", "license", "licence",
                 "license.txt", "licence.txt", "sha256sums", "checksums", "manifest"}


def select_instances(arguments):
    """[quantidade] [diretório]; caminho vazio ou ausente usa a busca padrão."""
    if arguments is None:
        directory, limit = ROOT / "instances", None
    else:
        if len(arguments) > 2:
            raise ValueError("Use --instancias [quantidade] [diretório]")
        directory, limit = None, None
        if arguments:
            try:
                limit = int(arguments[0])
            except ValueError:
                if len(arguments) != 1:
                    raise ValueError("Informe a quantidade inteira antes do diretório")
                directory = Path(arguments[0]) if arguments[0] else None
            else:
                if limit < 1:
                    raise ValueError("A quantidade de instâncias deve ser maior que zero")
                if len(arguments) == 2:
                    directory = Path(arguments[1]) if arguments[1] else None
    def candidates(folder):
        return sorted((f for f in folder.iterdir()
                       if f.is_file() and not f.name.startswith(".")
                       and f.name.casefold() not in SUPPORT_FILES
                       and f.suffix.lower() in INSTANCE_EXTENSIONS),
                      key=lambda f: (f.name.casefold(), f.name))
    if directory is None:
        directory = ROOT
        files = candidates(directory)
        if not files and (ROOT / "instances").is_dir():
            directory = ROOT / "instances"
            files = candidates(directory)
    else:
        directory = directory.expanduser().resolve()
        files = candidates(directory)
    directory = directory.resolve()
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


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--instancias", nargs="*", metavar="VALOR",
                   help='[quantidade] [diretório], em ordem alfabética; caminho vazio ou ausente '
                        'procura na raiz e depois em instances/; omitindo a opção usa instances/')
    p.add_argument("--saida", type=Path, default=DEFAULT_RESULTS,
                   help="diretório base das execuções (padrão: results/)")
    p.add_argument("--nome", help="nome opcional acrescentado à pasta desta execução")
    p.add_argument("-w", "--windows", action="store_true",
                   help="no Windows, usa o lançador executar.ps1")
    p.add_argument("--repeticoes", type=int, default=30)
    p.add_argument("--sem-buscas-locais", dest="buscas_locais", action="store_false",
                   help="executa somente os métodos construtivos; por padrão aplica BL1 e BL2")
    p.set_defaults(buscas_locais=True)
    args = p.parse_args()
    if args.windows:
        try:
            return launch_windows(sys.argv[1:])
        except ValueError as error:
            p.error(str(error))
    if args.repeticoes < 2:
        p.error("Use pelo menos 2 repetições")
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
                    instance_selection=dict(directory=str(instance_directory),
                                            requested_count=instance_limit,
                                            available_count=available_instances,
                                            selected_count=len(files), order="name_casefold"),
                    source_sha256={f.name: hashlib.sha256(f.read_bytes()).hexdigest()
                                   for f in (ROOT/'smc.py', ROOT/'executar.py', ROOT/'resultados.py', ROOT/'executar.ps1')},
                    instances=[])
    rows, parts, summary = [], [], []
    methods = ['HC1', 'HC2', 'HC3']
    for path in files:
        graph = read_graph(path)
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
    for name, data in [('execucoes.csv', rows), ('resumo.csv', summary)]:
        with (output/name).open('w', newline='', encoding='utf-8') as f:
            writer=csv.DictWriter(f, fieldnames=list(data[0]));writer.writeheader();writer.writerows(data)
    (output/'particoes.json').write_text(json.dumps(parts, ensure_ascii=False, indent=2), encoding='utf-8')
    (output/'ambiente.json').write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f"{len(rows)} medições gravadas em {output}")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
