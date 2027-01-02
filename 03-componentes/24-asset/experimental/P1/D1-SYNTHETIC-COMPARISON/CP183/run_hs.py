"""CP183: synthetic evidence composition only. No market rows, formal phase or lock.
The existing offline composition, measured_structure status policy, and structural
edge computation run against explicitly artificial measurement records. No
candle-derived interpretation is implied by the records.
"""
import sys,hashlib,json
from pathlib import Path
from unittest.mock import patch
from itertools import product
from dataclasses import asdict,is_dataclass
from collections import Counter
from decimal import Decimal as D
sys.path.insert(0,str(Path.cwd()/'cp182-synthetic'))
from run_hf import ROOT, E, SPEC, precheck, dump
from selection_adapters import *
from scored_metrics import delay_metrics,ratio
from scored_pair import pair_metric
from robust_reference import Cell,reference,ASSETS
from d1_metrics import robust_fence
from offline_pipeline import GROUPS,compose_group,compose_all,measured_structure
from selection_core import detector_neighbors
from p1_profiles import canonical_profile_id
from recurrence import recurrence,Evidence
import offline_pipeline as a
OUT=ROOT/'cp183-synthetic'
BASE_SUPPORT={c for i,c in enumerate(CELLS) if i%4<2}
# Four independent vertices in canonical 3 x 3 x 2 grid. Edges incident
# to them have a rejected neighbor, with zero churn. No conflicting edge.
ADJ=structural_neighbors()
INDEP=[]
for p in GRID:
 if not any((p,x) in ADJ or (x,p) in ADJ for x in INDEP):INDEP.append(p)
INDEP=tuple(INDEP[:4]);assert len(INDEP)==4
NOM_PARAM=GRID[len(GRID)//2]
def plain(x):
 if is_dataclass(x):return plain(asdict(x))
 if isinstance(x,D):return str(x)
 if isinstance(x,dict):
  if all(isinstance(k,str) for k in x):return {k:plain(v) for k,v in x.items()}
  return {'entries':[[plain(k),plain(v)] for k,v in sorted(x.items(),key=lambda x:str(x[0]))]}
 if isinstance(x,(list,tuple)):return [plain(v) for v in x]
 return x
def hash_obj(x):return hashlib.sha256(json.dumps(plain(x),sort_keys=True,separators=(',',':')).encode()).hexdigest()
def metric(c,tf,valid):
 n=90 if tf=='1d' else 540
 d=delay_metrics([1]*(5 if c in valid else 4))
 return {'SwingDensity':ratio(5 if c in valid else 4,n,1000,n,'TWO_SIDED'),'ConfirmationDelayMedian':d['ConfirmationDelayMedian'],'ConfirmationDelayP90':d['ConfirmationDelayP90']}
def detector_records(tf,method,mode):
 ds=registry(tf,method);chosen=tuple(ds)[len(ds)//2]; valid=BASE_SUPPORT
 if mode=='HS02-seven':valid=set(sorted(BASE_SUPPORT)[:-1])
 if mode=='HS02-twoasset':valid=set(CELLS[:8])
 if mode=='HS09-233':valid={CELLS[i] for i in (0,1,4,5,6,8,9,10)}
 ev={}
 for d in ds:
  ev[d]={'synthetic':{'gate':'PASS','worst_deadline':-2 if d==chosen else -1,'forbidden':0,'extra':0,'missed':0},'integrity':'PASS','cells':{c:metric(c,tf,valid if d==chosen else BASE_SUPPORT) for c in CELLS}}
 if mode=='HS08-missingcell':del ev[chosen]['cells'][CELLS[0]]
 if mode=='HS08-missingcoordinate':del ev[chosen]
 if mode=='HS08-unknown':ev[chosen]['integrity']='INCONCLUSIVE'
 if mode=='HS05-research':
  ev[chosen]['integrity']='INCONCLUSIVE'
 edges={}
 for ed in edge_population(tf,method,{})['edges']:
  edges[ed]={c:(D('.1'),D(0)) if c in BASE_SUPPORT else (None,None) for c in CELLS}
 # three edge reference medians only, for M1 group specifically
 if mode=='HS09-threeedges':edges={ed:v if i<3 else {c:(None,None) for c in CELLS} for i,(ed,v) in enumerate(edges.items())}
 return ev,edges,chosen
def structural_records(tf,method,retained,mode):
 n=90 if tf=='1d' else 540
 live=INDEP if mode=='HS06' else (NOM_PARAM,)
 if mode=='HS07':live=()
 # Store synthetic measurements at exact cell/coordinate granularity.
 gates=[];metrics={};edge_input={}
 cells={c:{'rows':('SYNTHETIC_RECORD_ONLY',c),'sha256':'NOT_A_MARKET_ARTIFACT'} for c in CELLS}
 for d,p in product(retained,GRID):
  deadline=D(live.index(p)) if mode=='HS06' and p in live else D(0)
  gate='PASS' if p in live else 'FAIL'
  if mode=='HS10' and p==NOM_PARAM:gate='FAIL'
  gates.append({'detector':d,'parameters':p,'gate':gate,'worst_deadline':deadline})
  pid=canonical_profile_id(method,tf,registry(tf,method)[d],dict(zip(('q','b','m'),p)))
  for ci,c in enumerate(CELLS):
   ind=(mode in ('HS03-abstain','HS03-hard') and p==NOM_PARAM and ci==0)
   hard=(mode in ('HS01','HS03-hard') and p==NOM_PARAM and ci==0)
   churn=3-live.index(p) if mode=='HS06' and p in live else 0
   # Coherent exposure for the quantized edge construction: a sequence
   # of churn+1 alternating trend/transition episodes, ending in trend.
   # All records remain artificial, not asserted as candle-derived.
   transition=(churn+1)//2 if not ind else 0
   trend=0 if ind else n-transition
   dly=metric(c,tf,BASE_SUPPORT)
   metrics[pid,c]={'counts':{'scored_bars':n,'direct_flips_full_replay':int(hard),'churn':churn,'eligible_protected_bars':0 if ind else 5,'trend_bars':trend},
      'regimes':{'INDETERMINATE':n if ind else 0,'TREND_UP':trend,'TRANSITION':transition},
      'hard_blocker':hard,'metrics':dly|{'RegimeChurn':ratio(churn,n,1000,n,'UPPER'),'IndeterminateRate':ratio(n if ind else 0,n,1,n,'UPPER',True),
               'ProtectedTurnover':ratio(0,trend,1000,5,'TWO_SIDED'),'MissingProtectedRate':ratio(0,0 if ind else 5,1,5,'UPPER',True)}}
 def fake_replay(rows,w,*,profile_id,detector,structural):
  assert rows[0]=='SYNTHETIC_RECORD_ONLY'
  return {'pid':profile_id,'c':rows[1],'detector':detector,'structural':structural}
 def fake_single(rows,r,w):
  result=metrics[r['pid'],r['c']];assert sum(result['regimes'].values())==result['counts']['scored_bars']
  return result
 def fake_pair(rows,x,y,w):
  c=rows[1];support=c in BASE_SUPPORT
  a=5 if support else 4;num=4
  event=pair_metric(num,a,a)
  ps=event
  if mode=='HS04-sparse':ps=pair_metric(4,4,4)
  if mode=='HS04-NA':ps=pair_metric(0,0,0)
  if mode=='HS04-mixed':ps=pair_metric(0,0,0) if support else pair_metric(4,4,4)
  edge_input[(x['pid'],y['pid'],c)]={'event':event,'ps':ps}
  return {'status':'COMPUTED','result':{'metrics':{'EventStability':event,'ProtectedSwingStability':ps}}}
 # Inject only observations at measurement boundary, not the assessment or
 # selection function. Real measured_structure computes HS03 precedence;
 # real structural_edge transforms paired support/metrics to observations.
 with patch.object(a,'structural_fixture_gate',return_value=gates),patch.object(a,'verify_fixture_rows',side_effect=lambda rows,*args,**kw: object()),patch.object(a,'replay',side_effect=fake_replay),patch.object(a,'single',side_effect=fake_single),patch('scored_metrics.single',side_effect=fake_single),patch('scored_pair.safe_pair',side_effect=fake_pair):
  assessments,edges=measured_structure(SPEC,tf,method,retained,cells)
 if mode=='HS08-missingedge':del edges[next(k for k in edges if NOM_PARAM in k[1:])]
 if mode=='HS08-missingassessment':assessments=[x for x in assessments if x.parameters!=NOM_PARAM]
 return assessments,edges,{'declared_fixture_gates':gates,'cell_metrics':metrics,'raw_pair_metrics':edge_input}
def group(tf,method,mode):
 ev,de,chosen=detector_records(tf,method,mode);raw={'detector_records':ev,'detector_edges':de}
 def provider(retained):
  assert retained==(chosen,), (tf,method,mode,retained,chosen)
  a,e,input_records=structural_records(tf,method,retained,mode)
  raw.update(assessments=a,structural_edges=e,input_records=input_records)
  return a,e
 out=compose_group(tf,method,ev,de,provider)
 return out,raw
# B is a prospective decision layer over unchanged observations and A stage
# outputs, not a new detector. This role assignment is artificial only.
def b_dispose(groups,optional_equivalence=frozenset(),primary_rejected=frozenset()):
 assert set(groups)==set(GROUPS)
 horizons={};blocks=[]
 for tf in ('4h','1d'):
  p=groups[tf,'M3']
  if (tf,'M3') in primary_rejected:state='REJECTED';why='MANDATORY_DEFECT_IN_ARTIFICIAL_PRIMARY'
  elif p['status']=='NO_ADMISSIBLE_PROFILE':state='HOLD';why='NO_PRIMARY_AVAILABLE'
  elif p['status']!='DIAGNOSTIC_PROPOSAL':state='HOLD';why='PRIMARY_UNRESOLVED'
  elif len(p['candidates'])!=1:state='HOLD';why='PRIMARY_NON_UNIQUE'
  else:
   unresolved=[g for g in ((tf,'M1'),(tf,'M2')) if groups[g]['status']=='INCONCLUSIVE' and g not in optional_equivalence]
   state='HOLD' if unresolved else 'ELIGIBLE_FOR_REVIEW'
   why='MANDATORY_COMPARATOR_UNRESOLVED' if unresolved else 'SYNTHETIC_MANDATORY_PREDICATES_RESOLVED'
  horizons[tf]={'status':state,'reason':why}
  if state!='ELIGIBLE_FOR_REVIEW':blocks.append(state)
 archive={str(k):v.get('structural_stage',{}).get('alternatives',v['candidates']) for k,v in groups.items()}
 return {'status':'REJECTED' if 'REJECTED' in blocks else 'HOLD' if blocks else 'ELIGIBLE_FOR_REVIEW','horizons':horizons,'archive':archive,'lock':None,'artificial_role_assignment':True,'optional_equivalence_assertions_only':list(optional_equivalence)}
def main():
 precheck()
 expected_extra=json.loads((OUT/'extra_pins.json').read_text())
 for f,h in expected_extra.items():assert hashlib.sha256((ROOT/'runner'/f).read_bytes()).hexdigest()==h
 nominal={};raw_nom={}
 for tf,method in GROUPS:
  g,raw=group(tf,method,'NOMINAL')
  assert g['status']=='DIAGNOSTIC_PROPOSAL' and len(g['candidates'])==1,(tf,method,g['status'],g.get('reason'))
  nominal[tf,method]=g;raw_nom[tf,method]=raw
 a_nom=compose_all(nominal);b_nom=b_dispose(nominal)
 assert a_nom['status']=='DIAGNOSTIC_PROPOSAL' and len(a_nom['candidates'])==6 and b_nom['status']=='ELIGIBLE_FOR_REVIEW'
 dump(OUT/'hs_nominal.json',plain({'raw':raw_nom,'groups':nominal,'A':a_nom,'B':b_nom}))
 print('NOMINAL PASS six groups',flush=True)
 cases=[]
 variants=[('HS01','M3','NO_ADMISSIBLE_PROFILE','DIAGNOSTIC_PROPOSAL','REJECTED'),
 ('HS02-seven','M3','INCONCLUSIVE','INCONCLUSIVE','HOLD'),('HS02-twoasset','M3','INCONCLUSIVE','INCONCLUSIVE','HOLD'),
 ('HS03-abstain','M3','INCONCLUSIVE','INCONCLUSIVE','HOLD'),('HS03-hard','M3','NO_ADMISSIBLE_PROFILE','DIAGNOSTIC_PROPOSAL','REJECTED'),
 ('HS04-sparse','M3','INCONCLUSIVE','INCONCLUSIVE','HOLD'),('HS04-NA','M3','DIAGNOSTIC_PROPOSAL','DIAGNOSTIC_PROPOSAL','ELIGIBLE_FOR_REVIEW'),('HS04-mixed','M3','INCONCLUSIVE','INCONCLUSIVE','HOLD'),
 ('HS05-research','M1','INCONCLUSIVE','INCONCLUSIVE','HOLD'),
 ('HS06','M3','INCONCLUSIVE','INCONCLUSIVE','HOLD'),
 ('HS07','M3','NO_ADMISSIBLE_PROFILE','DIAGNOSTIC_PROPOSAL','HOLD'),('HS07','M1','NO_ADMISSIBLE_PROFILE','DIAGNOSTIC_PROPOSAL','ELIGIBLE_FOR_REVIEW'),
 ('HS08-missingcell','M3','INCONCLUSIVE','INCONCLUSIVE','HOLD'),('HS08-missingcoordinate','M3','INCONCLUSIVE','INCONCLUSIVE','HOLD'),('HS08-unknown','M3','INCONCLUSIVE','INCONCLUSIVE','HOLD'),('HS08-missingedge','M3','INCONCLUSIVE','INCONCLUSIVE','HOLD'),('HS08-missingassessment','M3','INCONCLUSIVE','INCONCLUSIVE','HOLD'),
 ('HS09-233','M3','DIAGNOSTIC_PROPOSAL','DIAGNOSTIC_PROPOSAL','ELIGIBLE_FOR_REVIEW'),('HS09-threeedges','M1','INCONCLUSIVE','INCONCLUSIVE','HOLD'),
 ('HS10','M3','NO_ADMISSIBLE_PROFILE','DIAGNOSTIC_PROPOSAL','REJECTED')]
 for tf,(mode,meth,eg,ea,eb) in product(('4h','1d'),variants):
  g,raw=group(tf,meth,mode);groups=nominal|{(tf,meth):g};A=compose_all(groups)
  reject=frozenset({(tf,meth)}) if mode in ('HS01','HS03-hard','HS10') else frozenset()
  B=b_dispose(groups,primary_rejected=reject)
  assert (g['status'],A['status'],B['status'])==(eg,ea,eb),(tf,mode,meth,g['status'],A['status'],B['status'])
  extra={}
  if mode=='HS05-research':
   optional=b_dispose(groups,optional_equivalence=frozenset({(tf,meth)}));assert optional['status']=='ELIGIBLE_FOR_REVIEW';extra['B_artificial_equivalence']=optional
   # Explicitly represent three unique, unresolved challenger safeguards.
   # Without independent equivalent evidence, the group remains mandatory.
   extra['mandatory_negative_controls']={k:b_dispose(groups)['status'] for k in ('FALSE_TRANSITION','STALE_PROTECTED_SWING','EXCESSIVE_LATENCY')}
   assert set(extra['mandatory_negative_controls'].values())=={'HOLD'}
  if mode=='HS06':
   s=g['structural_stage'];assert s['reason']=='PARETO_CAPACITY_EXCEEDED' and len(s['alternatives'])==4
   vectors=[list(v.objectives) for v in s['vectors'] if v.status=='ADMISSIBLE'];assert len(vectors)==4
   extra['edge_realized_vectors']=vectors;extra['archive_capacity_4_still_HOLD']=B['status']
  if mode=='HS04-NA':assert 'adjacent_ps_disagreement' in g['structural_stage']['excluded_na']
  if mode=='HS09-233':
   valid=sorted({CELLS[i] for i in (0,1,4,5,6,8,9,10)})
   ref=reference([Cell(*c,D(1),'VALID') for c in valid],direction='UPPER')
   assert ref['status']=='VALID';extra['folds']=ref
  if mode=='HS10':
   asset,seg=CELLS[0][0],'2025H1' # artificial label only, never read reserve
   x=recurrence([Evidence(asset,seg,k,'ROBUST_EXCESS') for k in ('SwingDensity','ConfirmationDelayMedian')],phase='VAL',timeframe=tf)
   y=recurrence([Evidence(asset,seg,k,'ROBUST_EXCESS') for k in ('SwingDensity','ProtectedTurnover')],phase='VAL',timeframe=tf)
   assert not x['material_recurrence'] and y['material_recurrence'];extra['recurrence']=[x,y]
  if mode.startswith('HS03'):
   statuses=[z.status for z in raw['assessments'] if z.parameters==NOM_PARAM]
   assert statuses==['INCONCLUSIVE' if mode=='HS03-abstain' else 'REJECTED'];extra['assessment']=statuses
  record={'tf':tf,'variant':mode,'group':meth,'raw':raw,'group_result':g,'A':A,'B':B,'extra':extra}
  with (OUT/'hs_cases.jsonl').open('a') as f:f.write(json.dumps(plain(record),separators=(',',':'))+'\n')
  cases.append({'tf':tf,'variant':mode,'group':meth,'group_result':g['status'],'A':A['status'],'B':B['status'],'A_candidates':len(A['candidates']),'extra':plain(extra)})
  print(tf,mode,meth,g['status'],A['status'],B['status'],flush=True)
 dump(OUT/'hs_summary.json',{'nominal':{'A':a_nom['status'],'A_count':len(a_nom['candidates']),'B':b_nom['status']},'cases':cases})
if __name__=='__main__':main()
