"""CP183 supplemental HF evidence, pinned CP182 generator/engine only."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path.cwd()/'cp182-synthetic'))
from run_hf import *
from run_hf import _detect,_objects_visible_through
from d1_swings import true_range,wilder_atr,median_true_range,_threshold_detector,Swing
from structural_units import candle,run as unit_run
OUT=ROOT/'cp183-synthetic'
def fixture_labels(tf):
 return {label:(h,f) for h,(f,labels,_) in fixture_set(tf).items() for label in labels}
def vol_trace(rows,d,vol):
 # Independently reconstruct candidate extrema with frozen vol at the
 # extremum. Compare every confirmation to the uninstrumented detector.
 k=D(d['multiplier']) if d['method']=='M3' else D(d['percentage'])
 start=next((i for i,x in enumerate(vol) if x is not None),len(rows)) if d['method']=='M3' else 0
 state='UNINITIALIZED';h=l=None;trace=[];confirmed=[]
 for i,r in enumerate(rows):
  hh,ll,c=[D(r[x]) for x in ('high','low','close')]
  if i<start:trace.append({'index':i,'state':'WAIT_ESTIMATOR'});continue
  before=state
  if h is None or (state in ('UNINITIALIZED','UP_LEG') and hh>h[1]):h=(i,hh,vol[i])
  if l is None or (state in ('UNINITIALIZED','DOWN_LEG') and ll<l[1]):l=(i,ll,vol[i])
  hit_h=(c<=h[1]-k*h[2] if d['method']=='M3' else (h[1]-c)/h[1]>=k) if state!='DOWN_LEG' else False
  hit_l=(c>=l[1]+k*l[2] if d['method']=='M3' else (c-l[1])/l[1]>=k) if state!='UP_LEG' else False
  trig_h=(h[1]-k*h[2] if d['method']=='M3' else h[1]*(1-k)) if state!='DOWN_LEG' else None
  trig_l=(l[1]+k*l[2] if d['method']=='M3' else l[1]*(1+k)) if state!='UP_LEG' else None
  target=None
  if hit_h and hit_l:decision='AMBIGUOUS_BOOTSTRAP'
  elif hit_h:target=('HIGH',h[0],i,h[1],h[2]);decision='CONFIRM_HIGH'
  elif hit_l:target=('LOW',l[0],i,l[1],l[2]);decision='CONFIRM_LOW'
  else:decision='NONE'
  trace.append({'index':i,'state':before,'high_candidate':h if before!='DOWN_LEG' else None,'low_candidate':l if before!='UP_LEG' else None,'high_trigger':trig_h,'low_trigger':trig_l,'high_hit':hit_h,'low_hit':hit_l,'decision':decision})
  if target:
   confirmed.append(target)
   if hit_h:state='DOWN_LEG';l=(i,ll,vol[i])
   else:state='UP_LEG';h=(i,hh,vol[i])
 actual=_detect(rows,d).swings
 expected=[(s.kind,s.extremum_index,s.confirmation_index,D(s.price),None if s.volatility_ref is None else D(s.volatility_ref)) for s in actual]
 return trace,confirmed==expected,expected
def shock_job(arg):
 tf,d=arg;fs=fixture_labels(tf);results=[]
 for label in ('S1-A','S2-A','HF05-spike','HF05-persistent','HF06-spike','HF06-persistent'):
  h,f=fs[label];rows=f.candles;tr=true_range(rows);atr=wilder_atr(rows,14)
  v=(wilder_atr(rows,int(d['window'])) if d['estimator']=='WILDER_ATR' else median_true_range(rows,int(d['window']))) if d['method']=='M3' else [None]*len(rows)
  traces,eq,actual=vol_trace(rows,d,v)
  exact_frozen=all(s[-1]==v[s[1]] for s in actual) if d['method']=='M3' else True
  results.append(dict(tf=tf,detector=d,label=label,hash=h,trace_matches=eq,frozen_ref_matches=exact_frozen,vol=v,tr=tr,atr14=atr,candles=[{k:r[k] for k in ('high','low','close','open_time_us','interval_end_us')} for r in rows],trace=traces,actual=actual))
 return results
def initialization_job(arg):
 tf,d=arg;fs=fixture_labels(tf);out=[]
 for p in (0,10,14,34,48):
  h,f=fs['HF08-P'+str(p)];rows=f.candles;atr=wilder_atr(rows,14)
  v=(wilder_atr(rows,int(d['window'])) if d['estimator']=='WILDER_ATR' else median_true_range(rows,int(d['window']))) if d['method']=='M3' else None
  arr=next((i for i,x in enumerate(atr) if x is not None),None)
  est=next((i for i,x in enumerate(v) if x is not None),None) if v is not None else None
  sw=_detect(rows,d).swings;scored=next((s.confirmation_index for s in sw if s.confirmation_index>=p),None)
  first_sw=sw[0].confirmation_index if sw else None
  valid=(arr==13 and (v is None or est==int(d['window'])-1) and all(s.extremum_index>=est and D(s.volatility_ref)==v[s.extremum_index] for s in sw) if v is not None else arr==13)
  out.append(dict(tf=tf,detector=d,hash=h,prefix=p,comparator_init=arr,estimator_init=est,comparator_first_available_at_score=max(0,arr-p),estimator_first_available_at_score=None if est is None else max(0,est-p),first_swing=first_sw,first_scored_confirmation=None if scored is None else scored-p,comparator_end_us=rows[arr]['interval_end_us'],estimator_end_us=None if est is None else rows[est]['interval_end_us'],valid=valid))
 return out
def scale_job(arg):
 tf,d,q,b,m=arg;fs=fixture_labels(tf);out=[]
 for fam in ('S1','S2'):
  h,f=fs[fam+'-A'];h2,f2=fs['HF04-'+fam]
  a=run(f.candles,d,q,b,m)['islands'][0];z=run(f2.candles,d,q,b,m)['islands'][0]
  diff=[];count=0;bad=[]
  for key,fields in [('relations',('tolerance',)),('events',('reference_price','buffer')),('protected_swings',('price','buffer'))]:
   if len(a[key])!=len(z[key]):bad.append(key);continue
   for x,y in zip(a[key],z[key]):
    if any(x[k]!=y[k] for k in x if k not in fields):bad.append(key)
    for k in fields:
     v,w=x[k],y[k]
     if v is None or w is None:
      if v!=w:bad.append(key+'.'+k)
      continue
     count+=1;delta=abs(D(v)-D(w)/2)
     if delta:diff.append(dict(object=key,id=next(iter(x.values())),field=k,base=v,scaled=w,normalized_abs_delta=str(delta)))
  out.append(dict(tf=tf,detector=d,q=q,b=b,m=m,fixture=fam,input_sha=h,scaled_sha=h2,fields_checked=count,semantic_differences=bad,numeric_differences=diff))
 return out
def prefix_job(arg):
 tf,d,struct=arg;fs=fixture_labels(tf);results=[]
 labels=('S1-A','S2-A','HF09-gap78','HF09-gap204','HF10-cut60','HF10-cut61') if struct else ('S1-A',)
 for label in labels:
  h,f=fs[label];rows=f.candles;issues=[]
  if struct:
   full=run(rows,d,'0.50','0.25',2)
   for n in range(1,len(rows)+1):
    pre=run(rows[:n],d,'0.50','0.25',2)
    for part,target in zip(pre['islands'],full['islands']):
     if _objects_visible_through(part,part['bar_count']-1)!=_objects_visible_through(target,part['bar_count']-1):issues.append(n);break
   # Actual cut geometry output vs common full original causal snapshot.
   if label.startswith('HF10'):
    fullbase=run(fs['S1-A'][1].candles,d,'0.50','0.25',2)['islands'][0]
    if _objects_visible_through(full['islands'][0],len(rows)-1)!=_objects_visible_through(fullbase,len(rows)-1):issues.append('TRUNCATION')
  else:
   full=_detect(rows,d)
   for n in range(1,len(rows)+1):
    short=_detect(rows[:n],d)
    if short.swings!=tuple(s for s in full.swings if s.confirmation_index<n):issues.append(n)
  results.append(dict(tf=tf,detector=d,structural={'q':'0.50','b':'0.25','m':2} if struct else None,label=label,hash=h,cutoffs=len(rows),issues=issues))
 return results
def u03(tf,d,direction):
 p=D(d['percentage']);up=direction=='HIGH';target=D(100)*(1-p if up else 1+p)
 if up:
  seq=[(100,100,100*(1-p)-1,100),(target+D('.01'),D('99.99'),target-D('.01'),target+D('.01')),(target,D('99.99'),target-D('.01'),target)]
 else:
  seq=[(100,100/(1-p)+1,100,100),(target-D('.01'),target+1,D('100.01'),target-D('.01')),(target,target+1,D('100.01'),target)]
 rows=[candle(tf,i,*x) for i,x in enumerate(seq)];a=_detect(rows,d).swings;pfx=_detect(rows[:2],d).swings
 ok=not any(x.kind==direction for x in pfx) and len([x for x in a if x.kind==direction])==1 and a[-1].kind==direction and a[-1].extremum_index==0 and a[-1].confirmation_index==2 and D(a[-1].price)==100
 return dict(tf=tf,detector=d,direction=direction,target=target,rows=rows,swings=[asdict(x) for x in a],ok=ok)
def u07(tf,q,b,m,direction,neutral_type):
 rows=[];sw=[]
 # Initial qualifying cycle, then contradictory or equal-only cycle.
 # Contradiction tests resets without allowing equal/equal range to
 # alter the state machine. Equal-only is separately a non-direction test.
 pairs=[(110,90),(112,92)]
 if neutral_type=='mixed':pairs.append((114,89));pairs += [(114+2*j,89+2*j) for j in range(1,m+1)]
 else:pairs=[(110,90)]*(m+2)
 for hi,lo in pairs:
  for kind,price in [('HIGH',hi),('LOW',lo)]:
   if direction=='DOWN':kind='LOW' if kind=='HIGH' else 'HIGH';price=200-price
   i=len(rows)
   rows.extend([candle(tf,i,100,price if kind=='HIGH' else 100,price if kind=='LOW' else 100,100),candle(tf,i+1,100,'100.01','99.99',100)])
   sw.append(Swing(kind,i,rows[i]['open_time_us'],str(price),i+1,rows[i+1]['interval_end_us'],'UNIT','UNIT'))
 r=unit_run(rows,sw,q,b,m);classes=[c.classification for c in r.cycles];trend='TREND_'+direction
 expected=[direction,'NEUTRAL']+[direction]*m if neutral_type=='mixed' else ['NEUTRAL']*(len(pairs)-1)
 first=next((i for i,x in enumerate(r.regime_by_bar) if x==trend),None)
 ok=classes==expected and (first==r.cycles[-1].confirmation_index if neutral_type=='mixed' else first is None)
 return dict(tf=tf,q=q,b=b,m=m,direction=direction,variant=neutral_type,classes=classes,expected=expected,regimes=r.regime_by_bar,first=first,ok=ok)
def main():
 # precheck refers to CP182 OUT in its original module
 precheck()
 dr=[(tf,d) for tf in TF_US for d in detectors(tf)];sr=[(tf,d,q,b,m) for tf in TF_US for d in roster(tf) for q,b,m in product(Q,B,M)]
 jobs=[('shock',shock_job,[x for x in dr if x[1]['method']!='M1']),('initialization',initialization_job,dr),('scale',scale_job,sr),('prefix',prefix_job,[(tf,d,False) for tf,d in dr]+[(tf,d,True) for tf in TF_US for d in roster(tf)])]
 for name,fn,items in jobs:
  print('START',name,len(items),flush=True)
  with ProcessPoolExecutor(max_workers=6) as ex,(OUT/(name+'.jsonl')).open('w') as fp:
   for data in ex.map(fn,items):
    for record in data:fp.write(json.dumps(record,default=str,separators=(',',':'))+'\n')
  print('DONE',name,flush=True)
 u3=[u03(tf,d,di) for tf,d in dr if d['method']=='M2' for di in ('HIGH','LOW')]
 u7=[u07(*args) for args in product(TF_US,Q,B,M,('UP','DOWN'),('mixed','equal'))]
 dump(OUT/'supplemental_units.json',u3+u7)
 print('UNIT',len(u3),sum(x['ok'] for x in u3),len(u7),sum(x['ok'] for x in u7),flush=True)
if __name__=='__main__':main()
