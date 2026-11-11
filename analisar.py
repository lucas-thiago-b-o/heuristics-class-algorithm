"""Consolida construção e busca local; não altera as heurísticas."""
import csv
import json
import statistics as st
import argparse
from pathlib import Path
from resultados import DEFAULT_RESULTS, find_results_directory

ROOT = Path(__file__).resolve().parent
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--resultados',type=Path,default=DEFAULT_RESULTS,
               help='pasta de uma execução ou diretório base (padrão: execução mais recente em results/)')
try:
    OUT=find_results_directory(p.parse_args().resultados)
except (OSError, ValueError) as error:
    p.error(str(error))
print(f'Analisando resultados em: {OUT}')
REF = {'compiler':1.50649,'jstl':5.0,'nos':1.67748,'boxer':3.10110,
       'mtunis':2.31446,'ispell':2.36393,'jodamoney':2.74888,'rcs':2.27754,
       'apache_zip':5.76634,'star':3.83208,'bison':2.70390}
ORDER = list(REF)
rows = list(csv.DictReader((OUT/'execucoes.csv').open(encoding='utf-8')))
if not any('+' in r['method'] for r in rows):
    p.error('Esta execução não inclui busca local. Execute executar.py sem --sem-buscas-locais.')
for r in rows:
    for key in ['mq','ms']: r[key] = float(r[key])
    for key in ['seed','evaluations','k','moves']: r[key] = int(r[key])
starts={(r['instance'],r['method'],r['seed']):r for r in rows if '+' not in r['method']}
paired=[]
for r in rows:
    if '+' not in r['method']: continue
    h,bl=r['method'].split('+'); initial=starts[r['instance'],h,r['seed']]
    assert r['mq'] >= initial['mq']-1e-10
    paired.append(dict(instance=r['instance'],constructor=h,local_search=bl,seed=r['seed'],
        initial_mq=initial['mq'],final_mq=r['mq'],gain=r['mq']-initial['mq'],
        construction_ms=initial['ms'],local_ms=r['ms'],total_ms=initial['ms']+r['ms'],
        local_evaluations=r['evaluations'],total_evaluations=initial['evaluations']+r['evaluations'],
        moves=r['moves'],reference=REF[r['instance']],
        gap=max(0,100*(REF[r['instance']]-r['mq'])/REF[r['instance']])
    ))
summary=[]
for instance in ORDER:
    for h in ['HC1','HC2','HC3']:
        for bl in ['BL1','BL2']:
            rs=[r for r in paired if (r['instance'],r['constructor'],r['local_search'])==(instance,h,bl)]
            assert len(rs)==30
            values=[r['final_mq'] for r in rs]
            summary.append(dict(instance=instance,method=h+'+'+bl,initial_mean=st.mean(r['initial_mq'] for r in rs),
                mean=st.mean(values),sd=st.stdev(values),best=max(values),
                mean_gain=st.mean(r['gain'] for r in rs),median_local_ms=st.median(r['local_ms'] for r in rs),
                median_total_ms=st.median(r['total_ms'] for r in rs),mean_evaluations=st.mean(r['local_evaluations'] for r in rs),
                mean_moves=st.mean(r['moves'] for r in rs),improved=sum(r['gain']>1e-12 for r in rs),
                reference_hits=sum(abs(r['final_mq']-REF[instance])<=5.1e-6 for r in rs),
                best_gap=max(0,100*(REF[instance]-max(values))/REF[instance])))
for name,rs in [('comparacoes.csv',paired),('resumo-buscas.csv',summary)]:
    with (OUT/name).open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rs[0]));w.writeheader();w.writerows(rs)
parts=json.loads((OUT/'particoes.json').read_text(encoding='utf-8'))
assert len(rows)==2970 and len(paired)==1980 and len(parts)==2970
assert all(all(b>a+1e-12 for a,b in zip(r['trace'],r['trace'][1:])) for r in parts if 'trace' in r)
if (ROOT/'resultados-referencia/resumo.csv').exists():
    old=list(csv.DictReader((ROOT/'resultados-referencia/resumo.csv').open()))
    new=list(csv.DictReader((OUT/'resumo.csv').open()))
    lookup={(r['instance'],r['method']):r for r in new}
    assert all(abs(float(r['mean'])-float(lookup[r['instance'],r['method']]['mean']))<1e-12 for r in old)
print('VERIFICADO: 2970 registros; 1980 pares; históricos estritamente crescentes.')
for s in summary:
    print(s['instance'],s['method'],f"MQ={s['mean']:.4f} DP={s['sd']:.4f} melhor={s['best']:.4f} ganho={s['mean_gain']:.4f} BLms={s['median_local_ms']:.3f} totalms={s['median_total_ms']:.3f} gap={s['best_gap']:.2f}% hits={s['reference_hits']}")
report={}
for bl in ['BL1','BL2']:
    rs=[r for r in paired if r['local_search']==bl]
    report[bl]={'improved':sum(r['gain']>1e-12 for r in rs),'hits':sum(abs(r['final_mq']-REF[r['instance']])<=5.1e-6 for r in rs)}
for h in ['HC1','HC2','HC3']:
    wins={'BL1':0,'BL2':0,'ties':0,'faster_BL1':0,'faster_BL2':0}
    for instance in ORDER:
        a=next(s for s in summary if s['instance']==instance and s['method']==h+'+BL1')
        b=next(s for s in summary if s['instance']==instance and s['method']==h+'+BL2')
        if a['mean']>b['mean']+1e-12: wins['BL1']+=1
        elif b['mean']>a['mean']+1e-12: wins['BL2']+=1
        else:wins['ties']+=1
        wins['faster_BL1' if a['median_total_ms']<b['median_total_ms'] else 'faster_BL2']+=1
    report[h]=wins
(OUT/'indicadores.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
