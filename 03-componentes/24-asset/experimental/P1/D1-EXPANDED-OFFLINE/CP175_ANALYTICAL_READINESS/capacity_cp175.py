"""Synthetic stress sample only. No import or reading of market archives."""
import json, math,time,resource
from decimal import Decimal
from expanded_scope import scope
from expanded_pipeline import GROUPS
from expanded_selection import registry,GRID,structural_neighbors,edge_population,detector_cell,structural_edge
from scored_metrics import replay,single,TF_US
from p1_profiles import canonical_profile_id
from dev_selection_candidate import plain
from phase_control_d1002 import canonical
from expanded_executor_cp175 import metric_diagnostics
from expanded_scope import CELLS
def generate(tf):
    w=scope("DEV")["BTCUSDT",tf,"C1"];step=TF_US[tf]
    rows=[]
    for j,t in enumerate(range(w.start_us-90*86400000000,w.end_us,step)):
        if j in (25,110,167):continue
        island=sum(j>=x for x in (26,111,168))+1
        # Deterministic jagged artificial waveform, no observed prices.
        p=1000+int(85*math.sin(j*0.57))+int(29*math.sin(j*1.23))+(j%37)
        rows.append(dict(instrument="SYNTHETIC_ONLY",timeframe=tf,open_time_us=t,interval_end_us=t+step,analysis_island_id=f"CAPACITY-{tf}-{island}",open=str(p),high=str(p+6),low=str(p-6),close=str(p+2),volume="1",data_quality_flags=[]))
    return w,rows
def timed(fn):
    t=time.monotonic();v=fn();return v,time.monotonic()-t
def main():
    results=[]
    for tf,m in GROUPS:
        w,rows=generate(tf);ds=registry(tf,m);key=next(iter(ds));d=ds[key]
        v,dt=timed(lambda:detector_cell(rows,w,d))
        r=[];s=[];cost=[]
        for params in structural_neighbors()[0]:
            conf=dict(zip(("q","b","m"),params))
            result,t=timed(lambda:replay(rows,w,profile_id=canonical_profile_id(m,tf,d,conf),detector=d,structural=conf))
            met,u=timed(lambda:single(rows,result,w));r.append(result);s.append(met);cost.append(t+u)
        edge,et=timed(lambda:structural_edge(rows,w,*r))
        # Full 24-cell diagnostics for sizing only; repeated artificial metrics.
        diag,t=timed(lambda:metric_diagnostics({c:s[0]["metrics"] for c in CELLS}))
        results.append(dict(tf=tf,method=m,bars=len(rows),registered_detectors=len(ds),detector_neighbors=len(edge_population(tf,m,{})["edges"]),detector_sample_s=round(dt,4),structural_sample_s=round(max(cost),4),structural_pair_sample_s=round(et,4),diagnostic_sample_s=round(t,4),profile_sample_bytes=len(canonical(plain({"cells":{c:s[0] for c in CELLS},"diagnostics":diag}))),pair_sample_bytes=len(canonical(plain({c:edge for c in CELLS}))),swings=v["counts"]["confirmed_swings"]))
    print(json.dumps(dict(mode="SYNTHETIC_CAPACITY_SAMPLE_ONLY",results=results,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),indent=2))
if __name__=="__main__":main()
