# Asset PRO — CP138: ensaios sintéticos dirigidos (não normativo)
Data 2027-01-01. Runner congelado 48f0da14fd9f84856b07ab60f94bd3800158c407; manifesto CP129 blob f46907fe129f95b6d6e49aff6e7d9f24f96cfc40; 124/124 SHA-256 verificados antes e depois; Python 3.12.16. Apenas dados artificiais; nenhum acesso Neon ou mercado, nenhuma ativação, alteração de código produtivo ou seleção formal. Preservar CP137 e DF-01/CL01–03.

## Resultados
- A1–A3: history insuficiente -> INDETERMINATE; 8 controles direcionais, 1d/4h, m2/m3, alta/baixa corretos; dados constantes 120 candles, 120 INDETERMINATE, 0 swings, densidade VALID, sem hard blocker.
- B1–B3: série artificial 140 candles; Wilder ATR14 k1.0 vs k4.0 -> 63 vs 0 swings, atraso VALID vs NA, densidade VALID em ambos; ambos PASS nas fixtures claras; atraso n=0,1,4,5 -> NA, INCONCLUSIVE, INCONCLUSIVE, VALID.
- C1–C9: dados de observação fabricados, composição congelada; suporte completo -> front; 7 células numa única aresta -> INCONCLUSIVE; 8/3 -> front, 8/2 -> INCONCLUSIVE; escassez generalizada 33 arestas -> INCONCLUSIVE; PS NA universal -> exclusão explícita; aplicabilidade mista -> INCONCLUSIVE; pares (0,0)/(0,5)/(4,5)/(5,5) -> NA/INCONCLUSIVE/INCONCLUSIVE/VALID; perfil estrutural único inconclusivo bloqueia.
- D1/D2: 3 não dominados -> retenção diagnóstica; 4 -> INCONCLUSIVE, 4 alternativas preservadas.
- E1/E2: grupo inconclusivo bloqueia composição global; grupo conclusivamente sem admissível permite proposta dos demais.
- 19/19 assertions de casos PASS, confirmação em segunda execução. Regressões selecionadas 28/28 PASS. Não equivalem a 47 provas independentes ou certificação global. Unitários de estrutura com swings injetados, replay de candles artificiais e testes de agregação fabricados não provam causa no mercado real. Sem alteração de critérios.

## Reprodução
Em cópia do runner pinado, salvar o bloco Python abaixo exatamente como arquivo temporário fora do código produtivo (SHA-256 e90b6240035367d375b049478c2490583e04f5a1a8c2422ab0867b8545777013; saída textual original SHA-256 50683be850c23a44dd62370df18a6e491295674abec3616701b6ac8787d89e5b). Da raiz:
```sh
ROOT=$PWD
D="$ROOT/03-componentes/24-asset/experimental/P1/D1-002"
PYTHONPATH="$D/engine:$D:$ROOT/legacy" PYTHONDONTWRITEBYTECODE=1 python /tmp/cps_cp138_probe.py
(cd "$D" && PYTHONPATH="$D/engine:$D:$ROOT/legacy" PYTHONDONTWRITEBYTECODE=1 python -m unittest -v test_structural test_selection_adapters test_scored_metrics)
```

```python
"""Synthetic diagnostic only. No market inputs, persistence, or stage activation."""
from decimal import Decimal as D
from dataclasses import replace
from pathlib import Path
from selection_adapters import (CELLS, GRID, registry, detector_cell, detector_stage, structural_stage, structural_neighbors, StructuralAssessment, StructuralEvidence, structural_front, Observation, detector_fixture_summary)
from scored_metrics import Window, replay, single, delay_metrics, ratio
from scored_pair import pair_metric
from structural_units import candle, causal_prefix, run
from synthetic_gate import read_spec
from offline_pipeline import compose_all, GROUPS
from p1_profiles import canonical_profile_id
from test_structural import SPEC
from selection_core import detector_neighbors
from itertools import product
import json

out=[]
def check(name,condition,detail):
    if not condition: raise AssertionError((name,detail))
    out.append({"case":name,"status":"PASS","observed":detail})
def window(rows):
    return Window(rows[0]['open_time_us'],rows[-1]['interval_end_us'],'1d')

# A: deterministic actual engine; injected swings only for unit cases.
r,s=causal_prefix('1d','F2')
got=[run(r,s,'.25','0',m).regime_by_bar[-1] for m in (2,3)]
check('A1 insufficient structural history',got==['INDETERMINATE']*2,got)
directional={}
for tf,fid,m in product(('1d','4h'),('F1','F3'),(2,3)):
    r,s=causal_prefix(tf,fid)
    directional[f'{tf}/{fid}/m{m}']=run(r,s,'.25','0',m).regime_by_bar[-1]
check('A2 directional positive controls',all(v==('TREND_UP' if '/F1/' in k else 'TREND_DOWN') for k,v in directional.items()),directional)
flat=[candle('1d',i,100,101,99,100) for i in range(120)]
w=window(flat)
r=replay(flat,w,profile_id='flat',detector={'method':'M1','window':'2'},structural={'q':'0.25','b':'0','m':'2'})
m=single(flat,r,w)
check('A3 valid abstention over full exposure',m['regimes']['INDETERMINATE']==120 and m['counts']['confirmed_swings']==0 and not m['hard_blocker'] and m['metrics']['SwingDensity'].support=='VALID',{'scored':120,'indeterminate':m['regimes']['INDETERMINATE'],'swings':m['counts']['confirmed_swings'],'hard_blocker':m['hard_blocker'],'density_support':m['metrics']['SwingDensity'].support})
# B: actual detector replay of bounded artificial oscillations.
rows=[]
for i in range(140):
    c=D(100)+[D(0),D(1),D(0),D(-1)][i%4]
    rows.append(candle('1d',i,c,c+D('.5'),c-D('.5'),c))
w=window(rows)
dets=[{'method':'M3','estimator':'WILDER_ATR','window':'14','multiplier':k} for k in ('1.0','4.0')]
obs=[detector_cell(rows,w,d) for d in dets]
check('B1 selectivity control',obs[0]['counts']['confirmed_swings']>=5 and obs[1]['counts']['confirmed_swings']==0 and all(o['metrics']['SwingDensity'].support=='VALID' for o in obs),[{'k':d['multiplier'],'swings':o['counts']['confirmed_swings'],'delay_support':o['metrics']['ConfirmationDelayMedian'].support,'density_support':o['metrics']['SwingDensity'].support} for d,o in zip(dets,obs)])
spec=read_spec(SPEC)
fg=[detector_fixture_summary(spec,'1d',d)['gate'] for d in dets]
check('B2 clear-fixture control',fg==['PASS','PASS'],fg)
bound=[(n,delay_metrics([1]*n)['ConfirmationDelayMedian'].support) for n in (0,1,4,5)]
check('B3 latency support boundary',[s for _,s in bound]==['NA','INCONCLUSIVE','INCONCLUSIVE','VALID'],bound)
# C: fabricated evidence (no real DEV); actual aggregation/stage code.
v=Observation(D('.1'),'VALID'); u=Observation(None,'INCONCLUSIVE'); na=Observation(None,'NA')
d=next(iter(registry('4h','M1')))
a=[StructuralAssessment(d,p,'ADMISSIBLE',D(j),0) for j,p in enumerate(GRID)]
keys=[(d,x,y) for x,y in structural_neighbors()]
goodcells=tuple(CELLS[:4])+tuple(CELLS[4:6])+tuple(CELLS[8:10])
assert len(goodcells)==8 and len({c[0] for c in goodcells})==3
def edge(vcells=None,other=u):
    return {c:(v,v,v if vcells is None or c in vcells else other) for c in CELLS}
def stages(edges,assess=a):
    return structural_stage('4h','M1',[d],assess,edges)
base={k:edge() for k in keys}
r=stages(base)
check('C1 all comparisons supported',r['status']=='DIAGNOSTIC_FRONT',r['status'])
localized=base|{keys[0]:edge(goodcells[:-1])}
r=stages(localized)
check('C2 one insufficient comparison 7/16',r['reason']=='INSUFFICIENT_OR_MIXED_APPLICABILITY' and not r['selected'],r['reason'])
r=stages(base|{keys[0]:edge(goodcells)})
check('C3 eight valid cells across three assets',r['status']=='DIAGNOSTIC_FRONT',r['status'])
r=stages(base|{keys[0]:edge(CELLS[:8])})
check('C4 eight valid cells across two assets',r['reason']=='INSUFFICIENT_OR_MIXED_APPLICABILITY',r['reason'])
r=stages({k:edge(()) for k in keys})
check('C5 generalized shortage',r['reason']=='INSUFFICIENT_OR_MIXED_APPLICABILITY',{'blocked_edges':len(keys),'reason':r['reason']})
r=stages({k:edge((),na) for k in keys})
check('C6 genuine universal non-applicability',r['status']=='DIAGNOSTIC_FRONT' and r['excluded_na']==('adjacent_ps_disagreement',),r['excluded_na'])
r=stages(base|{keys[0]:edge((),na)})
check('C7 mixed applicability cannot become zero',r['reason']=='INSUFFICIENT_OR_MIXED_APPLICABILITY',r['reason'])
b=[pair_metric(n,a,b).support for n,a,b in ((0,0,0),(0,0,5),(4,4,5),(5,5,5))]
check('C8 pair support boundary',b==['NA','INCONCLUSIVE','INCONCLUSIVE','VALID'],b)
r=stages(base,[replace(a[0],status='INCONCLUSIVE')]+a[1:])
check('C9 single unresolved profile blocks structural grid',r['reason']=='INCOMPLETE_OR_UNRESOLVED_ASSESSMENT',r['reason'])
# D: identical front logic, fabricated objectives with explicit tradeoffs.
names=('worst_deadline','adjacent_churn_change')
for n in (3,4):
    vals=[StructuralEvidence(d,p,'ADMISSIBLE',(D(j),D(n-1-j)) if j<n else (D(20),D(20))) for j,p in enumerate(GRID)]
    r=structural_front('4h','M1',[d],vals,names)
    check(f'D{n-2} Pareto {n} non-dominated', (r['status']=='DIAGNOSTIC_FRONT' and len(r['selected'])==3) if n==3 else (r['reason']=='PARETO_CAPACITY_EXCEEDED' and not r['selected'] and len(r['alternatives'])==4),{'status':r['status'],'selected':len(r['selected']),'alternatives':len(r.get('alternatives',()))})
# E: distinction between conclusively no candidate and unresolved.
g={}
for tf,method in GROUPS:
    dd=next(iter(registry(tf,method).values()))
    pid=canonical_profile_id(method,tf,dd,dict(zip(('q','b','m'),GRID[0])))
    g[tf,method]={'scope':'OFFLINE_REHEARSAL','timeframe':tf,'method':method,'status':'DIAGNOSTIC_PROPOSAL','candidates':(pid,)}
first=GROUPS[0]
r=compose_all(g|{first:g[first]|{'status':'INCONCLUSIVE','candidates':()}})
check('E1 unresolved group blocks global output',r['status']=='INCONCLUSIVE' and not r['candidates'],{'blocked':len(r['blocked']),'candidates':len(r['candidates'])})
r=compose_all(g|{first:g[first]|{'status':'NO_ADMISSIBLE_PROFILE','candidates':()}})
check('E2 conclusively no candidate does not block other groups',r['status']=='DIAGNOSTIC_PROPOSAL' and len(r['candidates'])==5,{'candidates':len(r['candidates'])})
print(json.dumps(out,indent=2))
print('PASS',len(out))
```
