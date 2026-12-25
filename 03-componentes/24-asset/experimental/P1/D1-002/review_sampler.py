"""DF01 deterministic human-review sampler (offline, no data acquisition).
One group = one asset/timeframe/phase, max 1 DEV or 2 VAL/HOLDOUT.
Manifest hashes cover actual eligible windows and selection; no preview access.
"""
from dataclasses import dataclass,asdict
from decimal import Decimal as D
from itertools import combinations
from collections import Counter
from human_review import blinded_alias_map,sha256_obj
from robust_reference import ASSETS,DEV_SEGMENTS
from recurrence import SEGMENTS
from scored_metrics import aligned,delay_metrics,TF_US
from scored_pair import pair_metric
from iterative_matching import match_swings
from d1_swings import Swing

CONTEXT={"4h":120,"1d":90}

@dataclass(frozen=True)
class ReviewWindow:
    segment:str
    island:str
    start_us:int
    focal_us:int
    bars:int
    aliases:tuple[str,...]
    # only valid diagnostics; missing is not zero
    pairs:tuple[tuple[str,str,D],...]
    delays:tuple[tuple[str,D],...]

def diagnostics(rows,w,profile_runs,segment,alias_map):
    """Generate windows within one cell using causal prefix, focal inside score.
    A full context ends at the focal close. For an entirely short island keep
    its last scored focal as a truncated diagnostic, as in the legacy sampler.
    """
    if not profile_runs or set(profile_runs)!=set(alias_map) or len(set(alias_map.values()))!=len(alias_map):raise ValueError("profile/alias mismatch")
    profiles=sorted(profile_runs,key=alias_map.get);aliases=tuple(alias_map[p] for p in profiles)
    allparts={p:list(aligned(rows,profile_runs[p],w)) for p in profiles}
    base=allparts[profiles[0]];out=[]
    for k,(bars,island,lo,hi) in enumerate(base):
        if lo==hi:continue
        sw={}
        for p in profiles:
            bb,i,pl,ph=allparts[p][k]
            if (bb,pl,ph)!=(bars,lo,hi):raise ValueError("scope mismatch")
            sw[p]=tuple(Swing(**s) for s in i["swings"])
        n=CONTEXT[w.timeframe]
        ends=range(max(lo,n-1),hi) if hi>=n else (hi-1,)
        for end in ends:
            start=max(0,end-n+1);pairs=[];delays=[]
            scored={p:[s for s in sw[p] if start<=s.confirmation_index<=end] for p in profiles}
            for p in profiles:
                d=delay_metrics([s.confirmation_index-s.extremum_index for s in scored[p]])["ConfirmationDelayP90"]
                if d.support=="VALID":delays.append((alias_map[p],d.value))
            for a,b in combinations(profiles,2):
                ma=match_swings([s for s in scored[a] if s.extremum_index>=start],[s for s in scored[b] if s.extremum_index>=start],bars[:end+1],timeframe=w.timeframe)
                m=pair_metric(ma.match_count,ma.eligible_count_a,ma.eligible_count_b)
                if m.support=="VALID":pairs.append((alias_map[a],alias_map[b],D(1)-m.value))
            out.append(ReviewWindow(segment,island["analysis_island_id"],bars[start]["open_time_us"],bars[end]["interval_end_us"],end-start+1,aliases,tuple(pairs),tuple(delays)))
    return tuple(out)

def sample_group(*,phase,asset,timeframe,windows,alias_map):
    if phase not in ("DEV","VAL","HOLDOUT") or asset not in ASSETS or timeframe not in CONTEXT:raise ValueError("invalid group")
    segments=DEV_SEGMENTS if phase=="DEV" else SEGMENTS[phase]
    n=CONTEXT[timeframe];expected=tuple(sorted(alias_map.values()))
    if not expected or len(set(expected))!=len(expected):raise ValueError("invalid alias map")
    ordered=sorted(windows,key=lambda w:(w.focal_us,w.segment,w.island))
    seen=set()
    for w in ordered:
        if w.segment not in segments or w.focal_us in seen or w.bars<1 or w.bars>n or w.start_us+w.bars*TF_US[timeframe]!=w.focal_us or w.aliases!=expected:raise ValueError("invalid or duplicate window")
        seen.add(w.focal_us)
        pairids=[(a,b) for a,b,_ in w.pairs];delayids=[a for a,_ in w.delays]
        if len(set(pairids))!=len(pairids) or len(set(delayids))!=len(delayids) or any(a not in expected or b not in expected or a>=b or not v.is_finite() or not D(0)<=v<=D(1) for a,b,v in w.pairs) or any(a not in expected or not v.is_finite() or v<0 for a,v in w.delays):raise ValueError("invalid diagnostic")
    full=[w for w in ordered if w.bars==n]
    pool=full or ordered
    ranked=[(v,w.focal_us,a,b,w) for w in pool for a,b,v in w.pairs]
    chosen=None;reviewed=Counter()
    def record(role,window,aliases,reason,value=None):
        if window is None:return {"role":role,"status":"NO_ELIGIBLE_CASE"}
        reviewed.update(aliases)
        return {"role":role,"status":"SELECTED","window":asdict(window),"display_aliases":aliases,"diagnostic":reason,"value":value,"truncated_context":window.bars<n}
    if ranked:
        v,_,a,b,chosen=min(ranked,key=lambda x:(-x[0],x[1],x[2],x[3]))
        first=record("DIAGNOSTIC",chosen,(a,b),"MAX_BASE_DISAGREEMENT",v)
    else:
        ranked=[(v,w.focal_us,a,w) for w in pool for a,v in w.delays]
        if ranked:
            v,_,a,chosen=min(ranked,key=lambda x:(-x[0],x[1],x[2]))
            first=record("DIAGNOSTIC",chosen,(a,),"MAX_DELAY_P90",v)
        else:first=record("DIAGNOSTIC",None,(),None)
    cases=[first]
    if phase!="DEV":
        remaining=[w for w in full if w!=chosen]
        med=remaining[(len(remaining)-1)//2] if remaining else None
        alias=min(expected,key=lambda a:(reviewed[a],a))
        cases.append(record("CHRONOLOGICAL_MEDIAN",med,(alias,),None))
    manifest={"experiment":"ASSET-P1-D1-002","phase":phase,"asset":asset,"timeframe":timeframe,
              "context_bars":n,"alias_map_sha256":sha256_obj(alias_map),"eligible_windows_sha256":sha256_obj([asdict(w) for w in ordered]),
              "window_count":len(ordered),"full_count":len(full),"cases":cases,"reviewed":dict(sorted(reviewed.items()))}
    return manifest|{"manifest_sha256":sha256_obj(manifest)}

def answer_template(manifests):
    """No unselected case row; user-facing CSV dialect semicolon."""
    import csv,io
    f=io.StringIO(newline="");wr=csv.writer(f,delimiter=";",lineterminator="\n")
    wr.writerow(("caso","Q1","Q2","Q3","Q4","Q5","Q6","Q7","Nota"))
    seen=set()
    for m in sorted(manifests,key=lambda x:(x["asset"],x["timeframe"])):
        if m["manifest_sha256"]!=sha256_obj({k:v for k,v in m.items() if k!="manifest_sha256"}):raise ValueError("manifest mismatch")
        for j,c in enumerate(m["cases"],1):
            if c["status"]!="SELECTED":continue
            ident=f'{m["asset"]}-{m["timeframe"]}-C{j:02d}'
            if ident in seen:raise ValueError("duplicate case")
            seen.add(ident);wr.writerow((ident,)+("",)*8)
    return f.getvalue()
