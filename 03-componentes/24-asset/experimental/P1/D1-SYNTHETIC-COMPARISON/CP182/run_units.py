"""Directed artificial predicate tests; no market inputs."""
from run_hf import *
from structural_units import candle,causal_prefix,run as unit_run,check_case
from d1_swings import fixed_window_pivots,_threshold_detector,Swing
from d1_structure import _relation_for,_cycle_class,build_structure
from unittest.mock import patch
from selection_adapters import *
from scored_pair import pair_metric
from robust_reference import reference,Cell
from d1_metrics import robust_fence
from recurrence import recurrence,Evidence
from traceback import format_exc
results=[]
def test(id,tf,variant,fn):
 try: data=fn();results.append(dict(id=id,tf=tf,variant=variant,status='PASS',detail=data))
 except Exception as e:results.append(dict(id=id,tf=tf,variant=variant,status='FAIL',detail=str(e),trace=format_exc()))
def bars(tf,hlc):return [candle(tf,i,c,h,l,c) for i,(h,l,c) in enumerate(hlc)]
def m1(tf,hs,ls,kind,expected):
 rs=bars(tf,[(h,l,(D(h)+D(l))/2) for h,l in zip(hs,ls)])
 a=fixed_window_pivots(rs,2);p=fixed_window_pivots(rs[:4],2)
 actual=[(s.kind,s.extremum_index,s.confirmation_index) for s in a.swings if s.extremum_index==2];assert not p.swings and actual==expected,actual
 return dict(actual=actual,anomalies=a.anomalies)
def thresh(tf,method,direction,refresh=False):
 up=direction=='HIGH'; th=D('.05') if method=='M2' else D(2)
 if method=='M2':
  seq=[(100,95,100),(99,95,95.01),(99,95,95)] if up else [(106,100,100),(105,101,104.99),(105,101,105)]
  v=None; price=D(100)
 else:
  seq=[(100,95,100),(99,95,96.01),(99,95,96)] if up else [(105,100,100),(105,101,103.99),(105,101,104)]
  v=list(map(D,[2,5,6]));price=D(100)
  if refresh:
   seq=[(100,95,100),(101,99,101),(100,95,96),(100,95,95)] if up else [(105,100,100),(101,99,99),(105,100,104),(105,100,105)]
   v=list(map(D,[2,3,1,7]));price=D(101 if up else 99)
 rs=bars(tf,seq); kwargs=dict(method=method,threshold=th,profile_id='UNIT',volatility=v)
 a=_threshold_detector(rs,**kwargs);p=_threshold_detector(rs[:-1],**(kwargs|{'volatility':None if v is None else v[:-1]}))
 target=[s for s in a.swings if s.kind==direction];assert not any(s.kind==direction for s in p.swings) and len(target)==1
 s=target[0];assert D(s.price)==price and s.confirmation_index==len(rs)-1 and s.extremum_index==int(refresh)
 if v:assert D(s.volatility_ref)==v[int(refresh)]
 return asdict(s)
def bootstrap(tf,method):
 rs=bars(tf,[(110,90,100),(109,91,108)]);v=[D(2)]*2 if method=='M3' else None
 pars=dict(method=method,threshold=D(2) if v else D('.05'),profile_id='UNIT',volatility=v)
 a=_threshold_detector(rs,**pars);p=_threshold_detector(rs[:1],**(pars|{'volatility':v[:1] if v else None}))
 assert not p.swings and any(x['type']=='AMBIGUOUS_BOOTSTRAP' for x in p.anomalies) and len(a.swings)==1 and a.swings[0].kind=='LOW' and a.swings[0].confirmation_index==1
 if v:assert not _threshold_detector(rs,**(pars|{'volatility':[None,None]})).swings
 return asdict(a.swings[0])
def rel(tf,q):
 def sw(kind,p):return Swing(kind,0,ORIGIN,str(p),1,ORIGIN+2*TF_US[tf],'UNIT','UNIT')
 delta=D(4)*D(q)
 out=[]
 for kind in ('HIGH','LOW'):
  for d,expected in [(delta,'EH' if kind=='HIGH' else 'EL'),(-delta,'EH' if kind=='HIGH' else 'EL'),(delta+D('.01'),'HH' if kind=='HIGH' else 'HL'),(-delta-D('.01'),'LH' if kind=='HIGH' else 'LL')]:
   observed,tol=_relation_for(sw(kind,100),sw(kind,100+d),atr=D(4),equality_q=D(q));assert observed==expected and tol==delta
   out.append(observed)
 return out
def cycles(tf,fid,q,b,m):
 rows,sw=causal_prefix(tf,fid);r=unit_run(rows,sw,q,b,m);kind='UP' if fid=='F1' else 'DOWN'
 cs=[c for c in r.cycles if c.classification==kind]
 first=next(i for i,x in enumerate(r.regime_by_bar) if x=='TREND_'+kind);assert first==cs[m-1].confirmation_index,(first,cs[m-1])
 assert _cycle_class('HH','LL')==_cycle_class('EH','EL')=='NEUTRAL'
 return dict(first=first,qualifying=[c.confirmation_index for c in cs])
def event(tf,b,mirror=False,gap=False):
 z=D(4)*D(b);h=D(100);seq=[(100,99,99.5),(99.8,99,99.5),(102.5,99.5,h+z),(103,100,h+z+D('.01')),(103,96,h-z),(101,96,h-z-D('.01'))]
 seq=[(D(str(a)),D(str(l)),D(str(c))) for a,l,c in seq]
 if mirror:seq=[(200-l,200-a,200-c) for a,l,c in seq]
 rs=bars(tf,seq);kind='LOW' if mirror else 'HIGH'; sw=Swing(kind,0,rs[0]['open_time_us'],'100',1,rs[1]['interval_end_us'],'UNIT','UNIT')
 # isolate gap after a break, replay clean suffix, no prior reference
 with patch('d1_structure.wilder_atr',side_effect=lambda rows,n:[D(4)]*len(rows)):
  r=build_structure(rs,[sw],equality_q='0.25',break_b=b,trend_m=2)
  if gap:
   r2=build_structure(rs[4:],[],equality_q='0.25',break_b=b,trend_m=2);assert not r2.events
 ref=f'SW-{kind}-0-1';a=[(e.bar_index,e.event_type) for e in r.events if e.reference_id==ref]
 assert a==[(2,'BREACH'),(3,'PCSB'),(5,'RECLAIM')],a
 return a
def negative(tf,fid,q,b,m):
 rows,sw=causal_prefix(tf,fid);start=len(rows)
 n=[109,110.5,108.9,110]
 if fid=='F3':n=[200-n[0],200-n[2],200-n[1],200-n[3]]
 rows.append(candle(tf,start,*n));r=unit_run(rows,sw,q,b,m)
 assert not any(x.action.startswith('PROMOTE:') and x.bar_index==start for x in r.protected_swings)
 for c in SPEC['unit_fixtures'][fid]['candles']:rows.append(candle(tf,len(rows),c['o'],c['h'],c['l'],c['c']))
 r=unit_run(rows,sw,q,b,m)
 p=[x for x in r.protected_swings if x.action.startswith('PROMOTE:') and x.bar_index>=start]
 assert len(p)==1 and p[0].bar_index==start+1 and p[0].extremum_index==sw[-1].extremum_index
 assert r.regime_by_bar[start+2]=='TRANSITION' and r.integrity_by_bar[start+2]=='BROKEN'
 return dict(promotion=asdict(p[0]),regimes=r.regime_by_bar[start:])
def b_disposition(mandatory,primary,unique,independent=False):
 if mandatory=='REJECTED':return 'REJECTED'
 if mandatory!='VALID' or primary!='VALID' or not unique or not independent:return 'HOLD'
 return 'ELIGIBLE_FOR_REVIEW'
def hs(tf):
 ds=registry(tf,'M2');d=next(iter(ds));N=90 if tf=='1d' else 540
 cells={c:{'SwingDensity':ratio(5,N,1000,N,'TWO_SIDED'),'ConfirmationDelayMedian':delay_metrics([1]*5)['ConfirmationDelayMedian']} for c in CELLS}
 def stage(valid,failed=False,missing=False):
  ev={x:dict(synthetic=dict(gate='PASS' if x==d and not failed else 'FAIL',worst_deadline=0,forbidden=0,extra=0),integrity='PASS',cells={c:(m if c in valid else m|{'ConfirmationDelayMedian':delay_metrics([1]*4)['ConfirmationDelayMedian']}) for c,m in cells.items() if not missing or c!=CELLS[-1]}) for x in ds}
  return detector_stage(tf,'M2',ev,{})
 nominal=set(CELLS);zero=stage(nominal);assert zero['status']!='INCONCLUSIVE' and zero['selected'],zero
 def h1():
  r=stage(nominal,True);assert not r['selected'] and b_disposition('REJECTED','VALID',True,True)=='REJECTED';return r['status']
 test('HS01',tf,'gate hard rejection (detector adapter)',h1)
 def h2():
  cases=[set(CELLS[i] for i in (0,1,4,5,8,12,13)),set(CELLS[:8])]
  r=[stage(x)['status'] for x in cases];assert r==['INCONCLUSIVE']*2;return r
 test('HS02',tf,'delay support',h2)
 def h4():
  def obs(p):return Observation(p.value if p.support=='VALID' else None,p.support)
  v=Observation(D('.1'),'VALID');a=obs(pair_metric(4,4,4));z=obs(pair_metric(0,0,0))
  assert a.support=='INCONCLUSIVE' and z.support=='NA'
  cases=[{c:(v,v,a) for c in CELLS},{c:(v,v,z) for c in CELLS},{c:(v,v,z if i%2 else a) for i,c in enumerate(CELLS)}]
  actual=[aggregate_structural_edge(x)[2]['status'] for x in cases];assert actual==['INCONCLUSIVE','NA','INCONCLUSIVE'];return actual
 test('HS04',tf,'pair kernel and per-edge aggregate',h4)
 def h5():
  a=b_disposition('VALID','VALID',True,False);b=b_disposition('VALID','VALID',True,True);assert (a,b)==('HOLD','ELIGIBLE_FOR_REVIEW');return [a,b]
 test('HS05',tf,'B logic only; artificial equivalence flag',h5)
 def h6():
  vals=[(i,0,D('.30')-D('.10')*i,D('.10'),D('.10')) for i in range(4)]
  ev=[StructuralEvidence(d,p,'ADMISSIBLE' if i<4 else 'REJECTED',tuple(map(D,vals[i])) if i<4 else ()) for i,p in enumerate(GRID)]
  r=structural_front(tf,'M2',[d],ev,('worst_deadline','verified_defects','adjacent_churn_change','adjacent_event_disagreement','adjacent_ps_disagreement'))
  assert r['reason']=='PARETO_CAPACITY_EXCEEDED' and len(r['alternatives'])==4 and b_disposition('VALID','VALID',False,True)=='HOLD';return r['alternatives']
 test('HS06',tf,'direct vectors, not edge-realized',h6)
 test('HS08',tf,'missing cell/coordinate',lambda: (lambda r: (r['status'] if r['status']=='INCONCLUSIVE' else (_ for _ in ()).throw(AssertionError(r))))(stage(nominal,missing=True)))
 def h9():
  valid=[CELLS[i] for i in [0,1,4,5,6,8,9,10]]
  r=reference([Cell(*c,D(1),'VALID') for c in valid],direction='UPPER');s=reference([Cell(*c,D(1),'VALID') for c in CELLS[:8]],direction='UPPER');f=robust_fence([D(1)]*3,direction='UPPER')
  assert r['status']=='VALID' and s['status']!='VALID' and f['status']!='VALID'
  return [r['status'],s['status'],f['status']]
 test('HS09',tf,'reference folds and fence',h9)
 def h10():
  # Synthetic records only; VAL-shaped labels are API enum values, no VAL data or run.
  a,s=CELLS[0][0],'2025H1'
  x=recurrence([Evidence(a,s,k,'ROBUST_EXCESS') for k in ['SwingDensity','ConfirmationDelayMedian']],phase='VAL',timeframe=tf)
  y=recurrence([Evidence(a,s,k,'ROBUST_EXCESS') for k in ['SwingDensity','ProtectedTurnover']],phase='VAL',timeframe=tf)
  assert not x['material_recurrence'] and y['material_recurrence'];return [x['status'],y['status']]
 test('HS10',tf,'recurrence kernel artificial labels only',h10)
if __name__=='__main__':
 precheck()
 for tf in TF_US:
  test('U01',tf,'high',lambda:m1(tf,[101,102,105,103,102],[98,99,100,99,98],'HIGH',[('HIGH',2,4)]))
  test('U02',tf,'tie',lambda:m1(tf,[101,105,105,103,102],[98,99,100,99,98],'HIGH',[]))
  test('U02',tf,'dual',lambda:m1(tf,[101,102,105,103,102],[98,97,95,97,98],'HIGH',[]))
  test('U02',tf,'low',lambda:m1(tf,[102,101,100,101,102],[99,98,95,97,98],'LOW',[('LOW',2,4)]))
  for k in ('HIGH','LOW'):
   test('U03',tf,k,lambda:thresh(tf,'M2',k));test('U04',tf,k,lambda:thresh(tf,'M3',k));test('U04',tf,k+' refresh',lambda:thresh(tf,'M3',k,True))
  for method in ('M2','M3'):test('U05',tf,method,lambda:bootstrap(tf,method))
  for q in Q:test('U06',tf,q,lambda:rel(tf,q))
  for b,mirror in product(B,(False,True)):
   test('U08',tf,str((b,mirror)),lambda:event(tf,b,mirror));test('U10',tf,str((b,mirror)),lambda:event(tf,b,mirror,True))
  for q,b,m,fid in product(Q,B,M,('F1','F3')):
   test('U07',tf,str((q,b,m,fid)),lambda:cycles(tf,fid,q,b,m));test('U09',tf,str((q,b,m,fid)),lambda:negative(tf,fid,q,b,m))
  for q,b,m,fid in product(Q,B,M,('F1','F2','F3')):test('FROZEN_F',tf,str((q,b,m,fid)),lambda:check_case(SPEC,tf,fid,q,b,m))
  hs(tf)
 dump(OUT/'units.json',results)
 print(Counter((r['id'],r['status']) for r in results))
 for r in results:
  if r['status']=='FAIL':print(r['id'],r['tf'],r['variant'],r['detail'])
