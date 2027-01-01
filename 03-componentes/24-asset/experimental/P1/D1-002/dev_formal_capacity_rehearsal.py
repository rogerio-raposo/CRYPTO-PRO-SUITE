"""Offline synthetic maximum-retained structural roster; no scientific selection.
Short artificial candle shapes per cell, not full calendar market exposure.
Prints only counts, serialized sizes, timing. No live source/CRUD connection.
"""
import time
from dev_selection_candidate import _structure,registry,SPEC,plain,scope,canonical,GROUPS
from offline_pipeline import fixture_cells
from scored_metrics import validate_records
from synthetic_gate import read_spec

def measure_capacity():
    spec=read_spec(SPEC);data={};results=[];t=time.monotonic()
    for tf in ('4h','1d'):
        cells=fixture_cells(spec,tf)
        for (asset,segment),c in cells.items():
            w=scope('DEV')[asset,tf,segment]
            c['coverage']={'score_kept':sum(x['open_time_us']>=w.start_us for x in c['rows'])}
            c['islands']=len(validate_records(c['rows'],w))
        data[tf]=cells
    for tf,method in GROUPS:
        # Force three retained IDs only for sizing; not an admissibility decision.
        a,e,p=_structure(spec,tf,method,tuple(registry(tf,method))[:3],data[tf])
        n=len(canonical(plain({'structural_assessments':a,'structural_edges':e,'profiles':p})))
        results.append({'timeframe':tf,'method':method,'profiles':len(p),'neighbors':len(e),'bytes':n})
    return {'mode':'SYNTHETIC_CAPACITY_ONLY','groups':results,'elapsed_s':round(time.monotonic()-t,1)}

if __name__=='__main__':
    print(canonical(measure_capacity()).decode(),end='')
