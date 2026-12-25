"""Synthetic-only repeatable metric adapter diagnostic, no formal selection."""
import argparse,json
from pathlib import Path
from dataclasses import asdict,is_dataclass
from collections import Counter
from itertools import product
from synthetic_gate import read_spec,generate,detectors,TF_US
from scored_metrics import Window,replay,single
from scored_pair import safe_pair

def probe(spec):
    rows=[]
    for tf in TF_US:
        ds={}
        for d in detectors(tf):
            ds.setdefault(d["method"],[]).append(d)
        for method,fam,var in product(ds,spec["families"],spec["variants"]):
            f=generate(spec,fam,var,tf);w=Window(f.candles[f.warmup]["open_time_us"],f.candles[-1]["interval_end_us"],tf)
            cfg={"q":".25","b":"0","m":"2"}
            ar,br=(replay(f.candles,w,profile_id="TECH"+str(j),detector=d,structural=cfg) for j,d in enumerate(ds[method][:2]))
            a=single(f.candles,ar,w);b=single(f.candles,br,w);p=safe_pair(f.candles,ar,br,w)
            if a["hard_blocker"] or b["hard_blocker"]:raise AssertionError("hard blocker")
            if a["counts"]["scored_bars"]!=b["counts"]["scored_bars"]:raise AssertionError("exposure mismatch")
            rows.append(dict(tf=tf,method=method,fixture=f.name,a=a,b=b,pair=p))
    return rows
def main():
    p=argparse.ArgumentParser();p.add_argument("--spec",required=True);p.add_argument("--output",required=True);a=p.parse_args()
    rows=probe(read_spec(a.spec))
    Path(a.output).write_text(json.dumps(rows,sort_keys=True,indent=2,default=lambda x:asdict(x) if is_dataclass(x) else str(x))+"\n")
    print("pairs",len(rows),Counter(x["pair"]["status"] for x in rows))
    print("single cells",2*len(rows),"single metric supports",Counter(m.support for x in rows for k in ("a","b") for m in x[k]["metrics"].values()))
if __name__=="__main__":main()
