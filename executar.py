"""Executa construções; opcionalmente, ambas as buscas para cada início."""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import os
import platform
import random
import statistics as st
import sys
import time
from datetime import datetime, timezone
from smc import read_graph, construct, local_search, valid, mq

ROOT = Path(__file__).resolve().parent


def optional_read(path):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return None


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--instancias", type=Path, default=ROOT / "instances")
    p.add_argument("--saida", type=Path, default=ROOT / "resultados-locais")
    p.add_argument("--repeticoes", type=int, default=30)
    p.add_argument("--semente", type=int, default=1000)
    p.add_argument("--rcl", type=int, default=3)
    p.add_argument("--buscas-locais", action="store_true")
    args = p.parse_args()
    if args.repeticoes < 2 or args.rcl < 1:
        p.error("Use pelo menos 2 repetições e RCL positiva")
    files = sorted(f for f in args.instancias.iterdir() if f.is_file() and not f.name.startswith("."))
    if not files:
        p.error("Pasta de instâncias vazia")
    if args.saida.exists() and any(args.saida.iterdir()):
        p.error("Pasta de saída não vazia; escolha outra com --saida")
    args.saida.mkdir(parents=True, exist_ok=True)
    metadata = dict(date_utc=datetime.now(timezone.utc).isoformat(), python=sys.version,
                    platform=platform.platform(), processor=platform.processor(),
                    cpu_model=next((l.split(":", 1)[1].strip() for l in (optional_read('/proc/cpuinfo') or '').splitlines() if l.startswith('model name')), None),
                    logical_cpus=os.cpu_count(), cpu_quota=optional_read('/sys/fs/cgroup/cpu.max'),
                    memory_limit_bytes=optional_read('/sys/fs/cgroup/memory.max'),
                    clock=time.get_clock_info('perf_counter')._asdict() if hasattr(time.get_clock_info('perf_counter'), '_asdict') else str(time.get_clock_info('perf_counter')),
                    repetitions=args.repeticoes, first_seed=args.semente, rcl_size=args.rcl,
                    local_searches=args.buscas_locais,
                    source_sha256={f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in (ROOT/'smc.py', ROOT/'executar.py')},
                    instances=[])
    rows, parts, summary = [], [], []
    methods = ['HC1', 'HC2', 'HC3']
    for path in files:
        graph = read_graph(path)
        metadata['instances'].append(dict(name=path.name, n=graph.n, m=len(graph.edges),
            loops_removed=graph.loops_removed, duplicates_removed=graph.duplicates_removed,
            names=graph.names, sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
        for h in methods:
            start_labels, _, _ = construct(graph, h, random.Random(0), args.rcl)
            if args.buscas_locais:
                for bl in ['BL1', 'BL2']:
                    local_search(graph, start_labels, bl)
        for rep in range(args.repeticoes):
            order = methods[rep % 3:] + methods[:rep % 3]
            for h in order:
                seed = args.semente + rep
                rng = random.Random(seed)
                t = time.perf_counter_ns()
                labels, value, evaluations = construct(graph, h, rng, args.rcl)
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
        with (args.saida/name).open('w', newline='', encoding='utf-8') as f:
            writer=csv.DictWriter(f, fieldnames=list(data[0]));writer.writeheader();writer.writerows(data)
    (args.saida/'particoes.json').write_text(json.dumps(parts, ensure_ascii=False, indent=2))
    (args.saida/'ambiente.json').write_text(json.dumps(metadata, ensure_ascii=False, indent=2))
    print(f"{len(rows)} medições gravadas em {args.saida}")


if __name__ == '__main__':
    main()
