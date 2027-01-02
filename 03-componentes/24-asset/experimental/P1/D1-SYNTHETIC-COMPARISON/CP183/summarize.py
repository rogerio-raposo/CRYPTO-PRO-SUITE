"""Derive summary solely from CP183 and CP182 artificial evidence."""
import json,statistics,hashlib
from pathlib import Path
from collections import Counter
from decimal import Decimal as D
ROOT=Path.cwd();OUT=ROOT/'cp183-synthetic'
def read(n):return json.loads((OUT/n).read_text())
def readl(n):return [json.loads(l) for l in (OUT/n).open()]
def dump(n,x):(OUT/n).write_text(json.dumps(x,sort_keys=True,default=str,separators=(',',':'))+'\n')
hs=read('hs_summary.json');shock=readl('shock.jsonl');ini=readl('initialization.jsonl');scale=readl('scale.jsonl');prefix=readl('prefix.jsonl');units=read('supplemental_units.json')
assert len(hs['cases'])==40 and len(shock)==612 and len(ini)==570 and len(scale)==288 and len(prefix)==162 and len(units)==156
def key(x):return (x['tf'],tuple(sorted(x['detector'].items())))
base={(key(x),x['label']):x for x in shock if x['label'].endswith('-A')}
contrasts=[]
for label in ('HF05-spike','HF05-persistent','HF06-spike','HF06-persistent'):
 fam='S1-A' if '05' in label else 'S2-A'
 for method in ('M2','WILDER_ATR','MEDIAN_TR'):
  z=[x for x in shock if x['label']==label and x['detector'].get('estimator',x['detector']['method'])==method]
  ds=[len(x['actual'])-len(base[key(x),fam]['actual']) for x in z]
  contrasts.append({'label':label,'method':method,'n':len(ds),'more':sum(v>0 for v in ds),'same':sum(v==0 for v in ds),'fewer':sum(v<0 for v in ds),'min':min(ds),'max':max(ds)})
# Complete HF08 time to determinate state through join to CP182 known
# structural evidence, without re-running or changing the structural roster.
lookup={(key(x),x['hash']):x for x in ini}
struct_init=[]
for l in (ROOT/'cp182-synthetic'/'structure.jsonl').open():
 r=json.loads(l);tf=r['tf'];hours=4 if tf=='4h' else 24
 for c in r['cases']:
  if not any(x.startswith('HF08-P') for x in c['labels']):continue
  x=lookup[key(r),c['id']];g=c['first_after_score']
  struct_init.append(dict(tf=tf,detector=r['detector'],q=r['q'],b=r['b'],m=r['m'],fixture_sha=c['id'],prefix=x['prefix'],comparator_first_available_at_score=x['comparator_first_available_at_score'],estimator_first_available_at_score=x['estimator_first_available_at_score'],first_scored_swing=x['first_scored_confirmation'],first_determinate_index=g,first_determinate_elapsed_hours=None if g is None else (g+1)*hours,first_determinate_close_us=None if g is None else 946684800000000+(x['prefix']+g+1)*hours*3600000000,regime_counts=c['regimes']))
assert len(struct_init)==720
dump('structural_initialization.json',struct_init)
numeric=[d for x in scale for d in x['numeric_differences']]
hs_summary={'nominal':hs['nominal'],'contrasts':len(hs['cases']),'A_status':dict(Counter(x['A'] for x in hs['cases'])),'B_status':dict(Counter(x['B'] for x in hs['cases'])),'optional_equivalence_cases':sum('B_artificial_equivalence' in x['extra'] for x in hs['cases']),'comparator_negative_controls':sum(len(x['extra'].get('mandatory_negative_controls',{})) for x in hs['cases']),'pareto_vector_examples':[x['extra']['edge_realized_vectors'] for x in hs['cases'] if x['variant']=='HS06']}
summary={'status':'DIRECTED_SYNTHETIC_COMPARISON_COMPLETE_AT_DECLARED_SCOPE_NOT_QUALIFICATION','HS':hs_summary,'HF':{'shock_cases':len(shock),'trace_mismatches':sum(not x['trace_matches'] for x in shock),'frozen_vol_mismatches':sum(not x['frozen_ref_matches'] for x in shock),'shock_contrasts':contrasts,'initialization_detector_cases':len(ini),'initialization_invalid':sum(not x['valid'] for x in ini),'structural_initialization_records':len(struct_init),'scale_cases':len(scale),'scale_numeric_fields':sum(x['fields_checked'] for x in scale),'scale_numeric_differences':len(numeric),'scale_difference_categories':dict(Counter(x['field'] for x in numeric)),'scale_max_normalized_residual':str(max(D(x['normalized_abs_delta']) for x in numeric)),'scale_semantic_differences':sum(bool(x['semantic_differences']) for x in scale),'prefix_cutoffs_total':sum(x['cutoffs'] for x in prefix),'detector_prefix_cutoffs':sum(x['cutoffs'] for x in prefix if x['structural'] is None),'structure_prefix_cutoffs':sum(x['cutoffs'] for x in prefix if x['structural'] is not None),'prefix_cases_with_issues':sum(bool(x['issues']) for x in prefix),'U03_checks':sum('target' in x for x in units),'U07_checks':sum('classes' in x for x in units),'supplemental_units_pass':sum(x['ok'] for x in units)},'limitations':['HS measurements are synthetic record injection, not full candle-derived nominal six-group evidence or market qualification. B primary M3 per horizon is only fictitious role and optional comparator proof flags artificial. No adopted B, no formal selection, no lock.','HS06 exact CP181 vector tested directly CP182; CP183 independent live vertices have quantized churn differences from integer counts (90/540 bars), not identical decimal values. Archive capacity example does not solve trade-off.','Scope of all-cutoff structural replays fixed CP182 directed detector roster, central q=.50 b=.25 m=2, six fixtures; all coordinates on S1-A detector only; no exhaustive structural grid or all-geometries/all-cutoffs claim.','Shock trace independently reconstructed and verified against actual emitted swings; open state not read from engine. M1 shock contrasts already CP182; not an estimator.','Scale exact numeric equality not achieved for recurring Decimal tolerance/buffer; semantic equal in tested cases, no proof of all boundary robustness. No rounding policy or tolerance change.','Independent evidence still uncertified. No real data acquisition/read/replay, VAL/HOLDOUT access or formal experiment. No parameter or gate changes.']}
dump('summary.json',summary);print(json.dumps(summary,indent=2))
