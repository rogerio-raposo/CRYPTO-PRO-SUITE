"""CP181 synthetic-only contrasts. Run from workspace root, no external inputs other than pinned fixture/code."""
import sys,os,json,hashlib,time,statistics
from pathlib import Path
from dataclasses import replace,asdict
from itertools import product
from collections import Counter
from decimal import Decimal as D
from concurrent.futures import ProcessPoolExecutor
ROOT=Path.cwd()
P=ROOT/'runner/03-componentes/24-asset/experimental/P1'
E=P/'D1-002'
for path in (E,ROOT/'runner/legacy',E/'engine'):sys.path.insert(0,str(path))
from synthetic_gate import *
from synthetic_evidence import swing_clock
from structural_integration import run,case
from structural_units import Q,B,M
from reference_audit import audit
from d1_runner import _detect, _sha256, assert_no_cross_island_objects,split_analysis_islands
from causal_validation import _objects_visible_through,assert_future_timestamp_audit
OUT=ROOT/'cp182-synthetic'
SPEC=read_spec(P/'P1_D1_002_SYNTHETIC_FIXTURE_SPEC.json')
FAM={f['id']:f for f in SPEC['families']}
def precheck():
 for n,h in json.loads((OUT/'pins.json').read_text()).items():
  assert hashlib.sha256((ROOT/'runner'/n).read_bytes()).hexdigest()==h,n
 assert len(list(detectors('1d')))==len(list(detectors('4h')))==57
def digest(f):
 return _sha256([f.candles,f.warmup])
def fixture_set(tf):
 gs={}
 def put(name,f,original=False):
  rows=f.candles
  assert all(x['instrument']=='SYNTHETIC_ONLY' and x['timeframe']==tf for x in rows)
  assert all(D(x['low'])>0 and D(x['low'])<=min(D(x['open']),D(x['close']))<=max(D(x['open']),D(x['close']))<=D(x['high']) for x in rows)
  for a,b in zip(rows,rows[1:]):
   gap=b['open_time_us']-a['interval_end_us']
   assert gap==(0 if a['analysis_island_id']==b['analysis_island_id'] else TF_US[tf])
  for kind,i,price,deadline in f.targets:
   assert i<deadline<len(rows)
   assert D(rows[i][kind.lower()])==price
  h=digest(f)
  if h not in gs:gs[h]=[f,[],original]
  gs[h][1].append(name)
  return f
 def create(fam,leg=12,num=1,den=1):
  return generate(SPEC,FAM[fam],dict(id='CP181',leg_bars=leg,amplitude_num=num,amplitude_den=den,wick_ticks=15),tf)
 for f,v in product(SPEC['families'],SPEC['variants']):
  z=generate(SPEC,f,v,tf);put(z.name,z,True)
 for fam,hf in [('S1','HF01'),('S2','HF02')]:
  for leg in (6,12,24,48):
   f=create(fam,leg);assert len(f.candles)==49+12*leg;put(f'{hf}-L{leg}',f)
  for num,den in [(1,2),(1,1),(2,1)]:put(f'HF03-{fam}-{num}of{den}',create(fam,24,num,den))
  f=create(fam);rows=tuple(x|{k:str(D(x[k])*2) for k in ('open','high','low','close')} for x in f.candles)
  put('HF04-'+fam,replace(f,candles=rows,targets=tuple((k,i,p*2,j) for k,i,p,j in f.targets),wick=30))
  for tag,pred in [('spike',lambda t:t==78),('persistent',lambda t:72<=t<=119)]:
   rows=tuple(x|{'high':str(max(D(x['open']),D(x['close']))+D('1.5')),'low':str(min(D(x['open']),D(x['close']))-D('1.5'))} if pred(t) else x for t,x in enumerate(f.candles))
   put(('HF05' if fam=='S1' else 'HF06')+'-'+tag,replace(f,candles=rows,targets=(),mode='DIAGNOSTIC'))
 f=create('S1')
 rows=tuple(f.candles[t]|dict(open='100',close='100',high='100.15',low='99.85') for t in range(144))
 put('HF07-flat',replace(f,candles=rows,targets=(),mode='DIAGNOSTIC'))
 f=create('S4')
 for warm in (0,10,14,34,48):
  if warm==48:put('HF08-P48',f);continue
  rows=tuple(x|dict(open_time_us=ORIGIN+i*TF_US[tf],interval_end_us=ORIGIN+(i+1)*TF_US[tf]) for i,x in enumerate(f.candles[48-warm:]))
  assert len(rows)==193+warm
  put('HF08-P'+str(warm),replace(f,candles=rows,targets=(),mode='DIAGNOSTIC',warmup=warm))
 for cut in (78,204):
  rows=tuple(x|dict(analysis_island_id='I2' if t>cut else 'I1') for t,x in enumerate(f.candles) if t!=cut)
  put('HF09-gap'+str(cut),replace(f,candles=rows,targets=(),mode='GAP'))
 f=create('S1')
 for cut in (60,61):
  put('HF10-cut'+str(cut),replace(f,candles=f.candles[:cut+1],targets=(),mode='DIAGNOSTIC'))
 assert len(gs)==41,(tf,len(gs))
 return gs
def signature(sw,scale=D(1)):
 return [(s.kind,s.extremum_index,s.confirmation_index,D(s.price)/scale,None if s.volatility_ref is None else D(s.volatility_ref)/scale) for s in sw]
def det_job(args):
 tf,d=args;results=[]; sig={}
 for h,(f,names,original) in fixture_set(tf).items():
  parts=split_analysis_islands(f.candles);sw=[];anom=[];fail=[]
  for iid,bars in parts:
   r=_detect(bars,d);assert_swing_invariants(r.swings)
   sw.append(r.swings);anom.extend(r.anomalies)
   for s in r.swings:
    assert s.extremum_index<=s.confirmation_index<len(bars)
    assert s.extremum_open_us==bars[s.extremum_index]['open_time_us'] and s.confirmation_end_us==bars[s.confirmation_index]['interval_end_us']
   for n in sorted({1,len(bars)//2,max(1,len(bars)-1)}):
    if signature(_detect(bars[:n],d).swings)!=signature([s for s in r.swings if s.confirmation_index<n]):fail.append('PREFIX')
  clock=swing_clock(f,sw[0]) if len(parts)==1 else {'status':'NA_ISLAND','targets':[]}
  gate=evaluate(f,d) if original or f.mode=='CLEAR' else {}
  results.append(dict(id=h,labels=names,original=original,count=len(f.candles),prefix=f.warmup,islands=len(parts),swings=sum(map(len,sw)),anomalies=dict(Counter(a['type'] for a in anom)),gate=gate,clock=clock,causal_issues=fail,signature=[signature(x) for x in sw]))
  for nm in names:sig[nm]=signature(sw[0],D(2) if nm.startswith('HF04') else D(1))
 scale={fam:sig['HF04-'+fam]==sig[fam+'-A'] for fam in ('S1','S2')}
 return dict(tf=tf,detector=d,scale=scale,cases=results)
def structural_job(args):
 tf,d,q,b,m=args;results=[]
 for h,(f,names,original) in fixture_set(tf).items():
  rr=run(f.candles,d,q,b,m);assert_no_cross_island_objects(rr);assert_future_timestamp_audit(rr,list(f.candles))
  parts=split_analysis_islands(f.candles);islands=rr['islands'];issues=[]
  audits=[audit(bars,i,b) for i,(_,bars) in zip(islands,parts)]
  if any(a['missing'] or a['extra'] or a['issues'] for a in audits):issues.append('REFERENCE_AUDIT')
  if any((x['previous_regime'],x['new_regime']) in {('TREND_UP','TREND_DOWN'),('TREND_DOWN','TREND_UP')} for i in islands for x in i['regime_changes']):issues.append('DIRECT_FLIP')
  for idx,(i,(_,bars)) in enumerate(zip(islands,parts)):
   if len(parts)>1 and run(bars,d,q,b,m)['islands'][0]!=i:issues.append('ISLAND_STATE_BRIDGE')
   for n in sorted({max(1,len(bars)//2),max(1,len(bars)-1)}):
    pre=run(bars[:n],d,q,b,m)['islands'][0]
    if _objects_visible_through(pre,n-1)!=_objects_visible_through(i,n-1):issues.append('PREFIX')
  originalissues=[]
  if original:
   orig=names[0];fam,var=orig.split('-');v=next(v for v in SPEC['variants'] if v['id']==var)
   originalissues=case(SPEC,tf,d,FAM[fam],v,q,b,m)['issues']
  regimes=Counter();first=None;events=[];ps=[];last=None
  offset=0
  for i in islands:
   for j,g in enumerate(i['regime_by_bar']):
    if offset+j>=f.warmup:
     regimes[g]+=1
     if first is None and g!='INDETERMINATE':first=offset+j-f.warmup
   events.extend(i['events']);ps.extend(i['protected_swings']);offset+=i['bar_count'];last=i['regime_by_bar'][-1]
  result=dict(id=h,labels=names,issues=issues,original_gate_issues=originalissues if original else None,regimes=regimes,first_after_score=first,last=last,events=events,protected=ps,run_sha256=rr['run_sha256'])
  if f.mode=='CLEAR' and len(islands)==1 and not original:
   result['label_at_anchor11']=islands[0]['regime_by_bar'][f.warmup+11*f.leg]
  results.append(result)
 return dict(tf=tf,detector=d,q=q,b=b,m=m,cases=results)
def roster(tf):
 from synthetic_gate import detectors
 ds=list(detectors(tf));m1=[d for d in ds if d['method']=='M1'];m2=[d for d in ds if d['method']=='M2'];m3=[d for d in ds if d['method']=='M3' and int(d['window'])==14 and D(d['multiplier'])==2]
 assert len(m3)==2
 return [m1[2],m2[1]]+m3
def dump(path,obj):path.write_text(json.dumps(obj,sort_keys=True,default=str,separators=(',',':'))+'\n')
if __name__=='__main__':
 precheck()
 manifest={tf:[{'hash':h,'labels':n,'bars':len(f.candles),'warmup':f.warmup,'original':o} for h,(f,n,o) in fixture_set(tf).items()] for tf in TF_US}
 dump(OUT/'geometry.json',manifest); print('PREFLIGHT PASS', {tf:len(x) for tf,x in manifest.items()},flush=True)
 # Deterministic directed structural contrasts, chosen in advance from roster, no DEV data or gate-driven choice.
 dr=[(tf,d) for tf in TF_US for d in detectors(tf)]
 sr=[(tf,d,q,b,m) for tf in TF_US for d in roster(tf) for q,b,m in product(Q,B,M)]
 dump(OUT/'plan.json',dict(detector=dr,structure=sr,coverage='directed structural, not complete grid; no method selection',fixture_count=41))
 print('PLAN',len(dr),len(sr),flush=True)
 phase=sys.argv[1] if len(sys.argv)>1 else 'all'
 with ProcessPoolExecutor(max_workers=6) as ex:
  if phase in ('all','det'):
   for j,v in enumerate(ex.map(det_job,dr)):
    with (OUT/'detector.jsonl').open('a') as fp:fp.write(json.dumps(v,default=str)+'\n')
    if (j+1)%19==0:print('detector',j+1,flush=True)
  if phase in ('all','struct'):
   for j,v in enumerate(ex.map(structural_job,sr)):
    with (OUT/'structure.jsonl').open('a') as fp:fp.write(json.dumps(v,default=str)+'\n')
    if (j+1)%18==0:print('structure',j+1,flush=True)
