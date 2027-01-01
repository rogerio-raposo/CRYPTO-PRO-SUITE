"""CP164 R1 stratified offline sampler. Reuses frozen ReviewWindow and diagnostics."""
from dataclasses import asdict
from decimal import Decimal as D
from collections import Counter
from itertools import product
import csv,io
from human_review import sha256_obj
from review_sampler import ReviewWindow,CONTEXT,diagnostics
from expanded_scope import EXPERIMENT,ORIGINAL,NEW,scope
from scored_metrics import TF_US

def _candidates(asset,tf,windows,aliases):
    n=CONTEXT[tf]
    expected=tuple(sorted(aliases.values()))
    if (not expected and windows) or len(set(expected))!=len(expected):raise ValueError("invalid alias map")
    seen=set()
    for w in windows:
        bound=scope("DEV").get((asset,tf,w.segment))
        if (bound is None or not w.island or w.focal_us in seen or not 1<=w.bars<=n
            or w.start_us+w.bars*TF_US[tf]!=w.focal_us or w.aliases!=expected
            or w.start_us%TF_US[tf] or not bound.start_us<w.focal_us<=bound.end_us
            or w.start_us<bound.start_us-90*86_400_000_000):raise ValueError("invalid or duplicate window")
        seen.add(w.focal_us)
        pairids=[(a,b) for a,b,_ in w.pairs];delayids=[a for a,_ in w.delays]
        if (len(set(pairids))!=len(pairids) or len(set(delayids))!=len(delayids)
            or any(a not in expected or b not in expected or a>=b or not v.is_finite() or not D(0)<=v<=D(1) for a,b,v in w.pairs)
            or any(a not in expected or not v.is_finite() or v<0 for a,v in w.delays)):
            raise ValueError("invalid diagnostic")
    pool=[w for w in windows if w.bars==n] or windows
    return [(asset,w,0,(a,b),v) for w in pool for a,b,v in w.pairs]+[(asset,w,1,(a,),v) for w in pool for a,v in w.delays]

def sample(groups):
    """All 24 asset/TF groups explicitly present, including empty window sets.
    Each group is (windows, alias_map); no fabricated replacement."""
    if set(groups)!=set(product(ORIGINAL+NEW,CONTEXT)):raise ValueError("incomplete group scope")
    manifests=[];source=[]
    for tf in sorted(CONTEXT):
        for label,assets in (("ORIGINAL",ORIGINAL),("NEW",NEW)):
            options=[]
            for asset in assets:
                windows,aliases=groups[asset,tf]
                windows=tuple(sorted(windows,key=lambda w:(w.focal_us,w.segment,w.island)))
                source.append(dict(asset=asset,timeframe=tf,window_sha256=sha256_obj([asdict(w) for w in windows]),alias_sha256=sha256_obj(aliases)))
                options.extend(_candidates(asset,tf,windows,aliases))
            chosen=[]
            for slot in (1,2):
                eligible=[x for x in options if x[0] not in {z[0] for z in chosen}]
                if not eligible:
                    manifests.append(dict(timeframe=tf,stratum=label,slot=slot,status="NO_ELIGIBLE_CASE"))
                    continue
                priority=min((x[1].bars!=CONTEXT[tf],x[2]) for x in eligible)
                eligible=[x for x in eligible if (x[1].bars!=CONTEXT[tf],x[2])==priority]
                if chosen:
                    opposite=[x for x in eligible if x[1].segment!=chosen[0][1].segment]
                    if opposite:eligible=opposite
                a,w,p,aliases,value=min(eligible,key=lambda x:(-x[4],x[1].focal_us,x[3],x[0],x[1].island))
                chosen.append((a,w,p,aliases,value))
                manifests.append(dict(timeframe=tf,stratum=label,slot=slot,status="SELECTED",asset=a,
                    window=asdict(w),display_aliases=aliases,diagnostic=("MAX_BASE_DISAGREEMENT" if p==0 else "MAX_DELAY_P90"),
                    value=value,truncated_context=w.bars<CONTEXT[tf]))
    body=dict(experiment=EXPERIMENT,mode="SYNTHETIC_ONLY",phase="DEV",formal_execution_authorized=False,
              sources=source,cases=manifests)
    return body|{"manifest_sha256":sha256_obj(body)}

def answer_template(m):
    if m.get("experiment")!=EXPERIMENT or m.get("manifest_sha256")!=sha256_obj({k:v for k,v in m.items() if k!="manifest_sha256"}):
        raise ValueError("review manifest mismatch")
    f=io.StringIO(newline="");w=csv.writer(f,delimiter=";",lineterminator="\n")
    w.writerow(("caso","Q1","Q2","Q3","Q4","Q5","Q6","Q7","Nota"))
    selected=[c for c in m["cases"] if c["status"]=="SELECTED"]
    keys=[(c["asset"],c["timeframe"]) for c in selected]
    if len(keys)>8 or len(keys)!=len(set(keys)):raise ValueError("review capacity")
    for c in selected:
        w.writerow((f'{c["asset"]}-{c["timeframe"]}-C01',)+("",)*8)
    return f.getvalue()
