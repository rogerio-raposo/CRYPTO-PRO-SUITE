from run_hf import *
from collections import defaultdict
DROWS=[json.loads(l) for l in (OUT/'detector.jsonl').open()]
SROWS=[json.loads(l) for l in (OUT/'structure.jsonl').open()]
U=json.loads((OUT/'units.json').read_text())
assert len(DROWS)==114 and len(SROWS)==144
dfa=Counter();sfa=Counter();checks=Counter();clocks=[];scale=Counter();maxdiff=D(0);rounding=0
for r in DROWS:
 for c in r['cases']:
  if c['original']:dfa[(r['tf'],r['detector']['method'],c['gate']['gate'])]+=1
  checks.update(c['causal_issues'])
 for fam in ('S1','S2'):
  a=next(x for x in r['cases'] if fam+'-A' in x['labels'])['signature'][0];b=next(x for x in r['cases'] if 'HF04-'+fam in x['labels'])['signature'][0]
  eq=[(x[:3],D(x[3])) for x in a]==[(x[:3],D(x[3])/2) for x in b]
  scale[(r['detector']['method'],'geometry_equal' if eq else 'geometry_diff')]+=1
  if eq:
   for x,y in zip(a,b):
    if x[4] is not None:
     d=abs(D(x[4])-D(y[4])/2);maxdiff=max(maxdiff,d);rounding+=bool(d)
for r in SROWS:
 for c in r['cases']:
  checks.update(c['issues'])
  if c['original_gate_issues'] is not None:sfa.update(c['original_gate_issues'])
for meth,leg in product(('M1','M2','M3'),(6,12,24,48)):
 vals=[t for r in DROWS if r['detector']['method']==meth for c in r['cases'] if any(n in c['labels'] for n in ('HF01-L'+str(leg),'HF02-L'+str(leg))) for t in c['clock']['targets']]
 delays=[t['evidence_delay'] for t in vals if t['evidence_delay'] is not None]
 clocks.append(dict(method=meth,leg=leg,targets=len(vals),matched=sum(t['status']=='MATCHED' for t in vals),median_bars=statistics.median(delays) if delays else None))
# Check structural scale at full timeline and normalized identity of classified events.
ss=[]
for r in SROWS:
 tf,d,q,b,m=[r[k] for k in ('tf','detector','q','b','m')]
 fs={label:f for f,labels,_ in fixture_set(tf).values() for label in labels}
 for fam in ('S1','S2'):
  a=run(fs[fam+'-A'].candles,d,q,b,m)['islands'][0];z=run(fs['HF04-'+fam].candles,d,q,b,m)['islands'][0]
  def sig(i):
   return [i['regime_by_bar'],i['integrity_by_bar'],[(x['reference_id'],x['event_type'],x['bar_index']) for x in i['events']],[(x['action'],x['kind'],x['extremum_index'],x['bar_index']) for x in i['protected_swings']]]
  ss.append(dict(tf=tf,detector=d,q=q,b=b,m=m,fixture=fam,semantic_equal=sig(a)==sig(z)))
dump(OUT/'structural_scale.json',ss)
# Geometry check exact unique extremum in +/-1 neighborhood; separate from matching tolerance.
geocheck=[]
for tf in TF_US:
 for h,(f,names,o) in fixture_set(tf).items():
  if f.mode!='CLEAR':continue
  for kind,i,p,deadline in f.targets:
   vals=[D(f.candles[j][kind.lower()]) for j in range(i-1,i+2)]
   if vals.count(p)!=1 or p!=(max(vals) if kind=='HIGH' else min(vals)):geocheck.append((tf,names,kind,i,str(p),list(map(str,vals))))
summary=dict(status='PARTIAL_COVERAGE_SYNTHETIC_ONLY',detector_profiles=114,structural_profiles=144,geometries_per_tf=41,detector_cases=4674,structural_cases=5904,original_detector_gates=[list(k)+[v] for k,v in sorted(dfa.items())],original_structural_cases=2304,original_structural_issues=dict(sfa),audit_issues=dict(checks),scale_behavior=[list(k)+[v] for k,v in sorted(scale.items())],scale_volatility_max_abs_normalized=str(maxdiff),scale_rounding_entries=rounding,structural_scale_cases=len(ss),structural_scale_semantic_differences=sum(not x['semantic_equal'] for x in ss),clear_geometry_uniqueness_issues=geocheck,clocks=clocks,unit_results=[list(k)+[v] for k,v in sorted(Counter((x['id'],x['status']) for x in U).items())],limits=['Structural directed 4 detectors per TF; full 18 q/b/m per detector, not full structural inventory; independent H-S six-group nominal construction and HS03/07 incomplete; U07 neutral kernel only, U10 reset isolated plus actual HF09; no full p-grid U03; no per-bar estimator logs in HF05/06 or comparator initialization timestamps HF08; exact structural scale numeric ref comparison not completed; no formal A vs B selection, no market validation'])
dump(OUT/'summary.json',summary)
print(json.dumps(summary,indent=2))
