"""Analisa resultados salvos de construção, busca local e ILS e referências da literatura."""
import argparse
import csv
import json
from pathlib import Path
import math
import statistics as st
from executar import DEFAULT_RESULTS, find_results_directory

ROOT = Path(__file__).resolve().parent
REF = {'compiler':1.50649,'jstl':5.0,'nos':1.67748,'boxer':3.10110,
       'mtunis':2.31446,'ispell':2.36393,'jodamoney':2.74888,'rcs':2.27754,
       'apache_zip':5.76634,'star':3.83208,'bison':2.70390}


def references_for(metadata):
    """Usa referências apenas para arquivos reconhecidos pelo nome e hash."""
    provenance = json.loads((ROOT/'config'/'proveniencia.json').read_text(encoding='utf-8'))
    hashes = {}
    for entry in provenance.get('files', []) + provenance.get('distributed_files', []):
        hashes.setdefault(entry['name'], set()).add(entry['sha256'])
    return {entry['name']: REF[entry['name']]
            for entry in metadata['instances']
            if entry['name'] in REF and entry['sha256'] in hashes.get(entry['name'], set())}


def gap(reference, quality):
    return None if reference is None else max(0, 100*(reference-quality)/reference)


def analyze(out):
    metadata = json.loads((out/'ambiente.json').read_text(encoding='utf-8'))
    repetitions = metadata['repetitions']
    names = [entry['name'] for entry in metadata['instances']]
    if not names or len(names) != len(set(names)) or repetitions < 2:
        raise ValueError('Metadados de instâncias ou repetições inválidos')
    order = [name for name in REF if name in names]
    order += sorted(set(names)-set(REF), key=lambda name: (name.casefold(), name))
    references = references_for(metadata)
    with (out/'execucoes.csv').open(encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f))
    if not any('+' in r['method'] for r in rows):
        raise ValueError('Esta execução não inclui busca local. Execute executar.py sem --sem-buscas-locais.')
    for r in rows:
        for key in ['mq','ms']: r[key] = float(r[key])
        for key in ['seed','evaluations','k','moves']: r[key] = int(r[key])
    starts = {(r['instance'],r['method'],r['seed']):r for r in rows if '+' not in r['method']}
    expected_starts = len(names)*3*repetitions
    if len(rows) != expected_starts*3 or len(starts) != expected_starts:
        raise ValueError('Quantidade de medições incompatível com os metadados')
    paired = []
    for r in rows:
        if '+' not in r['method']: continue
        h,bl = r['method'].split('+'); initial = starts[r['instance'],h,r['seed']]
        if r['mq'] < initial['mq']-1e-10:
            raise ValueError('Uma busca local piorou a qualidade da solução inicial')
        reference = references.get(r['instance'])
        paired.append(dict(instance=r['instance'],constructor=h,local_search=bl,seed=r['seed'],
            initial_mq=initial['mq'],final_mq=r['mq'],gain=r['mq']-initial['mq'],
            construction_ms=initial['ms'],local_ms=r['ms'],total_ms=initial['ms']+r['ms'],
            local_evaluations=r['evaluations'],total_evaluations=initial['evaluations']+r['evaluations'],
            moves=r['moves'],reference=reference,gap=gap(reference,r['mq'])))
    summary = []
    seeds = set(range(metadata['first_seed'],metadata['first_seed']+repetitions))
    for instance in order:
        reference = references.get(instance)
        for h in ['HC1','HC2','HC3']:
            for bl in ['BL1','BL2']:
                rs = [r for r in paired if (r['instance'],r['constructor'],r['local_search'])==(instance,h,bl)]
                if len(rs) != repetitions or {r['seed'] for r in rs} != seeds:
                    raise ValueError(f'Conjunto incompleto ou duplicado: {instance}, {h}+{bl}')
                values = [r['final_mq'] for r in rs]
                summary.append(dict(instance=instance,method=h+'+'+bl,
                    initial_mean=st.mean(r['initial_mq'] for r in rs),mean=st.mean(values),
                    sd=st.stdev(values),best=max(values),mean_gain=st.mean(r['gain'] for r in rs),
                    median_local_ms=st.median(r['local_ms'] for r in rs),
                    median_total_ms=st.median(r['total_ms'] for r in rs),
                    mean_evaluations=st.mean(r['local_evaluations'] for r in rs),
                    mean_moves=st.mean(r['moves'] for r in rs),improved=sum(r['gain']>1e-12 for r in rs),
                    reference_hits=None if reference is None else sum(abs(v-reference)<=5.1e-6 for v in values),
                    best_gap=gap(reference,max(values))))
    parts = json.loads((out/'particoes.json').read_text(encoding='utf-8'))
    if len(paired) != expected_starts*2 or len(parts) != len(rows):
        raise ValueError('Partições e medições possuem quantidades incompatíveis')
    if not all(all(b>a+1e-12 for a,b in zip(r['trace'],r['trace'][1:])) for r in parts if 'trace' in r):
        raise ValueError('Histórico de busca sem melhoria estrita')
    for name,rs in [('comparacoes.csv',paired),('resumo-buscas.csv',summary)]:
        with (out/name).open('w',newline='',encoding='utf-8') as f:
            w=csv.DictWriter(f,fieldnames=list(rs[0]));w.writeheader();w.writerows(rs)
    print(f'VERIFICADO: {len(rows)} registros; {len(paired)} pares; históricos estritamente crescentes.')
    for s in summary:
        gap_text = 'n/d' if s['best_gap'] is None else f"{s['best_gap']:.2f}%"
        hits_text = 'n/d' if s['reference_hits'] is None else str(s['reference_hits'])
        print(s['instance'],s['method'],f"MQ={s['mean']:.4f} DP={s['sd']:.4f} melhor={s['best']:.4f} ganho={s['mean_gain']:.4f} BLms={s['median_local_ms']:.3f} totalms={s['median_total_ms']:.3f} gap={gap_text} hits={hits_text}")
    report = {}
    for bl in ['BL1','BL2']:
        rs=[r for r in paired if r['local_search']==bl]
        report[bl]={'improved':sum(r['gain']>1e-12 for r in rs),
                    'hits':sum(r['reference'] is not None and abs(r['final_mq']-r['reference'])<=5.1e-6 for r in rs)}
    for h in ['HC1','HC2','HC3']:
        wins={'BL1':0,'BL2':0,'ties':0,'faster_BL1':0,'faster_BL2':0}
        for instance in order:
            a=next(s for s in summary if s['instance']==instance and s['method']==h+'+BL1')
            b=next(s for s in summary if s['instance']==instance and s['method']==h+'+BL2')
            if a['mean']>b['mean']+1e-12: wins['BL1']+=1
            elif b['mean']>a['mean']+1e-12: wins['BL2']+=1
            else: wins['ties']+=1
            wins['faster_BL1' if a['median_total_ms']<b['median_total_ms'] else 'faster_BL2']+=1
        report[h]=wins
    (out/'indicadores.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))


def analyze_ils(out):
    """Calcula referências e gaps após a execução, preservando os dados brutos."""
    files = ['ils-execucoes.csv', 'ils-resumo.csv', 'ils-particoes.json', 'ils-ambiente.json']
    if not any((out/name).exists() for name in files):
        return
    if not all((out/name).is_file() for name in files):
        raise ValueError('Arquivos da etapa ILS incompletos')
    metadata = json.loads((out/'ils-ambiente.json').read_text(encoding='utf-8'))
    names = [entry['name'] for entry in metadata['instances']]
    repetitions, iterations = metadata['repetitions'], metadata['iterations']
    if not names or len(set(names)) != len(names) or repetitions < 2 or iterations < 0:
        raise ValueError('Metadados ILS inválidos')
    methods = ('HC2+ILS', 'HC3+ILS', 'MS-HC3')
    seeds = range(metadata['first_seed'], metadata['first_seed']+repetitions)
    expected = {(name, method, seed) for name in names for method in methods for seed in seeds}
    with (out/'ils-execucoes.csv').open(encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f))
    indexed = {}
    for row in rows:
        for key in ['mq', 'ms']:
            row[key] = float(row[key])
            if not math.isfinite(row[key]) or row[key] < 0:
                raise ValueError('Medição ILS inválida')
        for key in ['seed', 'k', 'local_searches', 'delta_evaluations']:
            row[key] = int(row[key])
        key = row['instance'], row['method'], row['seed']
        if key in indexed or key not in expected:
            raise ValueError('Medição ILS duplicada ou fora dos metadados')
        if row['local_searches'] != iterations+1 or row['delta_evaluations'] < 0 or row['k'] < 1:
            raise ValueError('Contadores ILS incompatíveis com a configuração')
        indexed[key] = row
    if set(indexed) != expected:
        raise ValueError('Conjunto de medições ILS incompleto')
    parts = json.loads((out/'ils-particoes.json').read_text(encoding='utf-8'))
    seen = set()
    for part in parts:
        key = part['instance'], part['method'], part['seed']
        if key in seen or key not in indexed:
            raise ValueError('Partição ILS duplicada ou sem medição')
        seen.add(key)
        row = indexed[key]
        if abs(part['mq']-row['mq']) > 1e-10 or len(set(part['labels'])) != row['k']:
            raise ValueError('Partição ILS incompatível com a medição')
        history = part.get('history')
        if part['method'] != 'MS-HC3':
            if (not history or abs(history[-1]-row['mq']) > 1e-10
                    or len(history) != int(row['improvements'])+1
                    or not all(b > a+1e-12 for a, b in zip(history, history[1:]))):
                raise ValueError('Histórico ILS incompatível com as melhorias')
    if seen != expected:
        raise ValueError('Conjunto de partições ILS incompleto')
    references = references_for(metadata)
    compared, summary = [], []
    for row in rows:
        # Arquivos históricos podem conter gaps antigos: sempre recalcular aqui.
        base = {key: value for key, value in row.items()
                if key not in ('gap', 'reference', 'reference_hit')}
        reference = references.get(row['instance'])
        compared.append(dict(base, reference=reference, gap=gap(reference, row['mq']),
                             reference_hit=None if reference is None else
                             abs(row['mq']-reference) <= 5.1e-6))
    for instance in names:
        reference = references.get(instance)
        for method in methods:
            rs = [r for r in compared if (r['instance'], r['method']) == (instance, method)]
            values = [r['mq'] for r in rs]
            summary.append(dict(instance=instance, method=method, mean=st.mean(values),
                                sd=st.stdev(values), best=max(values), worst=min(values),
                                median_ms=st.median(r['ms'] for r in rs), reference=reference,
                                hits=None if reference is None else sum(r['reference_hit'] for r in rs),
                                mean_gap=None if reference is None else st.mean(r['gap'] for r in rs),
                                best_gap=gap(reference, max(values))))
    for name, data in [('ils-comparacoes.csv', compared), ('ils-resumo-comparacoes.csv', summary)]:
        with (out/name).open('w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=list(data[0]))
            writer.writeheader()
            writer.writerows(data)
    print(f'VERIFICADO ILS: {len(rows)} registros; referências e gaps calculados na análise.')
    for row in summary:
        gap_text = 'n/d' if row['best_gap'] is None else f"{row['best_gap']:.2f}%"
        hits = 'n/d' if row['hits'] is None else f"{row['hits']}/{repetitions}"
        print(row['instance'], row['method'], f"MQ={row['mean']:.4f} melhor={row['best']:.4f} gap={gap_text} hits={hits}")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--resultados',type=Path,default=DEFAULT_RESULTS,
                   help='pasta de uma execução ou diretório base (padrão: execução mais recente em results/)')
    try:
        out=find_results_directory(p.parse_args().resultados)
        print(f'Analisando resultados em: {out}')
        analyze(out)
        analyze_ils(out)
    except (OSError,ValueError,KeyError) as error:
        p.error(str(error))


if __name__=='__main__':
    main()
