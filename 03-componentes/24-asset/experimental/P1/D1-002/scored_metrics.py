"""D1-002 scored-cell adapter. No data acquisition or phase authorization.
Replay full causal input, then measure only the half-open scoring interval.
"""
from dataclasses import dataclass,asdict
from decimal import Decimal as D
from collections import Counter,defaultdict
from d1_metrics import type7_quantile
from d1_runner import run_profile,split_analysis_islands,assert_no_cross_island_objects,_sha256
from d1_structure import ENGINE_ID

TF_US={"4h":14_400_000_000,"1d":86_400_000_000}
DAY=86_400_000_000
TREND={"TREND_UP","TREND_DOWN"}
EVENTS=("BREACH","PCSB","CONTINUATION_BREAK","COUNTER_STRUCTURAL_BREAK","RECLAIM")
REGIMES=TREND|{"RANGE","TRANSITION","INDETERMINATE"}
class MetricError(ValueError):pass

@dataclass(frozen=True)
class Window:
    start_us:int
    end_us:int
    timeframe:str
    def __post_init__(self):
        if self.timeframe not in TF_US or type(self.start_us)!=int or type(self.end_us)!=int or self.start_us>=self.end_us:
            raise MetricError("bad scoring window")
        step=TF_US[self.timeframe]
        if self.start_us%step or self.end_us%step:raise MetricError("unaligned scoring window")
    @property
    def min_bars(self):return 90 if self.timeframe=="1d" else 540

def validate_records(rows,w):
    step=TF_US[w.timeframe];previous=None;ids=set();inst=None
    for row in rows:
        t,e=row["open_time_us"],row["interval_end_us"];iid=row["analysis_island_id"]
        if type(t)!=int or type(e)!=int or t%step or e-t!=step or t<w.start_us-90*DAY or e>w.end_us or row["timeframe"]!=w.timeframe:
            raise MetricError("outside causal window or interval")
        if not iid or not row.get("instrument"):raise MetricError("missing cell identity")
        if inst is None:inst=row["instrument"]
        if inst!=row["instrument"]:raise MetricError("mixed instruments")
        if previous is not None:
            prev_t,prev_e,prev_id=previous
            if t<prev_e:raise MetricError("overlap or out of order")
            if iid==prev_id and t!=prev_e:raise MetricError("unmarked gap")
            if iid!=prev_id and iid in ids:raise MetricError("reused island")
        ids.add(iid);previous=t,e,iid
    return split_analysis_islands(rows)

def replay(rows,w,*,profile_id,detector,structural):
    if ENGINE_ID!="ASSET-P1-D1-002-STRUCTURE-DF01-LIFECYCLE-R01":raise MetricError("engine identity")
    validate_records(rows,w)
    result=run_profile(rows,profile_id=profile_id,detector=detector,structural=structural)
    result["input_sha256"]=_sha256(list(rows))
    result["engine_id"]=ENGINE_ID
    result["run_sha256"]=_sha256({k:v for k,v in result.items() if k!="run_sha256"})
    return result

def aligned(rows,run,w):
    grouped=validate_records(rows,w);islands=run["islands"]
    if run.get("engine_id")!=ENGINE_ID or run.get("input_sha256")!=_sha256(list(rows)):raise MetricError("input or engine identity mismatch")
    if len(grouped)!=len(islands) or run["analysis_island_count"]!=len(islands) or run["evaluable_bars"]!=len(rows):
        raise MetricError("run/records mismatch")
    if _sha256({k:v for k,v in run.items() if k!="run_sha256"})!=run["run_sha256"]:raise MetricError("run hash mismatch")
    assert_no_cross_island_objects(run)
    for (iid,bars),i in zip(grouped,islands):
        n=len(bars)
        if (i["analysis_island_id"]!=iid or i["bar_count"]!=n or i["start_open_time_us"]!=bars[0]["open_time_us"] or i["end_interval_end_us"]!=bars[-1]["interval_end_us"] or
            len(i["regime_by_bar"])!=n or len(i["integrity_by_bar"])!=n or any(r not in REGIMES for r in i["regime_by_bar"])):
            raise MetricError("island timeline mismatch")
        if _sha256({k:v for k,v in i.items() if k!="result_sha256"})!=i["result_sha256"]:raise MetricError("island hash mismatch")
        for s in i["swings"]:
            x,c=s["extremum_index"],s["confirmation_index"]
            if not 0<=x<=c<n or s["extremum_open_us"]!=bars[x]["open_time_us"] or s["confirmation_end_us"]!=bars[c]["interval_end_us"]:raise MetricError("swing timestamp")
        for key,idx,ts in (("events","bar_index","timestamp_us"),("regime_changes","bar_index","timestamp_us"),("protected_swings","bar_index","timestamp_us"),("relations","confirmation_index","confirmation_end_us"),("cycles","confirmation_index",None)):
            for x in i[key]:
                j=x[idx]
                if not 0<=j<n or (ts and x[ts]!=bars[j]["interval_end_us"]):raise MetricError("object timestamp")
        # all input is at/before end; score only bars fully inside interval
        first=next((k for k,r in enumerate(bars) if r["open_time_us"]>=w.start_us),n)
        yield bars,i,first,n

@dataclass(frozen=True)
class Metric:
    value:D|None
    numerator:int|None
    denominator:int
    resolution:D|None
    support:str
    reason:str
    direction:str
    bounded_rate:bool=False

def ratio(num,den,scale,minimum,direction,bounded=False,pending=False):
    scale=D(scale)
    if den==0:return Metric(None,num,den,None,"NA","NO_DENOMINATOR",direction,bounded)
    status,reason=("INCONCLUSIVE","SUPPORT_RULE_UNRESOLVED") if pending else (("VALID","OK") if den>=minimum else ("INCONCLUSIVE","BELOW_MINIMUM"))
    return Metric(scale*D(num)/D(den),num,den,scale/D(den),status,reason,direction,bounded)

def delay_metrics(delays):
    n=len(delays);status="NA" if not n else "VALID" if n>=5 else "INCONCLUSIVE"
    reason="NO_CONFIRMED_OBJECTS" if not n else "OK" if n>=5 else "BELOW_MINIMUM"
    q=lambda p:type7_quantile(delays,D(p))
    return {name:Metric(q(p),None,n,D(1) if n else None,status,reason,"UPPER") for name,p in (("ConfirmationDelayMedian",".50"),("ConfirmationDelayP90",".90"))}|{"ConfirmationDelayIQR":None if not n else q(".75")-q(".25")}

def single(rows,run,w):
    counts=Counter({k:0 for k in ("scored_bars","prefix_bars_in_scored_islands","confirmed_swings","boundary_swings","interior_swings","churn","direct_flips","direct_flips_full_replay","promotions","trend_bars","eligible_protected_bars","missing_protected_bars","no_promotion_episodes","completed_episodes","short_lived")});event_counts=Counter({e:0 for e in EVENTS});regime_counts=Counter({k:0 for k in sorted(REGIMES)});durations=[];delays=[];episodes=[];first_regimes=[]
    for bars,i,lo,hi in aligned(rows,run,w):
        counts["direct_flips_full_replay"]+=sum((x["previous_regime"],x["new_regime"]) in {("TREND_UP","TREND_DOWN"),("TREND_DOWN","TREND_UP")} for x in i["regime_changes"])
        if lo==hi:continue
        counts["scored_bars"]+=hi-lo;counts["prefix_bars_in_scored_islands"]+=lo
        def scored(j):return lo<=j<hi
        sc=[s for s in i["swings"] if scored(s["confirmation_index"])]
        counts["confirmed_swings"]+=len(sc)
        counts["boundary_swings"]+=sum(s["extremum_index"]<lo for s in sc)
        counts["interior_swings"]+=sum(s["extremum_index"]>=lo for s in sc)
        delays.extend(s["confirmation_index"]-s["extremum_index"] for s in sc)
        for e in i["events"]:
            if e["event_type"] not in EVENTS:raise MetricError("unknown event type")
            if scored(e["bar_index"]):event_counts[e["event_type"]]+=1
        changes=[x for x in i["regime_changes"] if scored(x["bar_index"])]
        counts["churn"]+=len(changes)
        counts["direct_flips"]+=sum((x["previous_regime"],x["new_regime"]) in {("TREND_UP","TREND_DOWN"),("TREND_DOWN","TREND_UP")} for x in changes)
        regimes=i["regime_by_bar"];regime_counts.update(regimes[lo:hi])
        first=next((j-lo for j in range(lo,hi) if regimes[j]!="INDETERMINATE"),None);first_regimes.append(first)
        actions=defaultdict(list)
        for x in i["protected_swings"]:
            actions[x["bar_index"]].append(x)
            if scored(x["bar_index"]) and x["action"].startswith("PROMOTE:"):counts["promotions"]+=1
        # Reconstruct state across prefix; count exposure only in scored bars.
        active=None;seen_promotion=False;prior=None
        for j,r in enumerate(regimes):
            if r!=prior:seen_promotion=False
            for p in actions[j]:
                if p["action"].startswith("PROMOTE:"):active=p["kind"];seen_promotion=True
                elif p["action"].startswith("CLEAR:"):active=None
                else:raise MetricError("unknown protection action")
            if scored(j) and r in TREND:
                counts["trend_bars"]+=1
                if seen_promotion:
                    counts["eligible_protected_bars"]+=1
                    if active!=("LOW" if r=="TREND_UP" else "HIGH"):counts["missing_protected_bars"]+=1
            prior=r
        # Non-indeterminate episodes with both entry and exit scored. Expose
        # clipping as left/right censored; do not infer short duration from it.
        starts=[0]+[j for j in range(1,hi) if regimes[j]!=regimes[j-1]]
        for a,z in zip(starts,starts[1:]+[hi]):
            if z<=lo:continue
            label=regimes[a];left=a<lo;right=z==hi
            dur=z-max(a,lo);durations.append(dur)
            episodes.append({"regime":label,"scored_bars":dur,"left_censored":left,"right_censored":right})
            if label in TREND and not any(a<=p["bar_index"]<z and p["action"].startswith("PROMOTE:") for p in i["protected_swings"]):
                counts["no_promotion_episodes"]+=1
            if label!="INDETERMINATE" and not left and not right:
                counts["completed_episodes"]+=1
                if not any(a<c["confirmation_index"]<z for c in i["cycles"]):counts["short_lived"]+=1
    n=counts["scored_bars"]
    counts["prefix_bars_total"]=sum(r["open_time_us"]<w.start_us for r in rows)
    counts["expected_scored_bars"]=(w.end_us-w.start_us)//TF_US[w.timeframe]
    counts["unobserved_scored_bars"]=counts["expected_scored_bars"]-n
    rates={
        "SwingDensity":ratio(counts["confirmed_swings"],n,1000,w.min_bars,"TWO_SIDED"),
        "RegimeChurn":ratio(counts["churn"],n,1000,w.min_bars,"UPPER"),
        "IndeterminateRate":ratio(regime_counts["INDETERMINATE"],n,1,w.min_bars,"UPPER",True),
        "TransitionUtilization":ratio(regime_counts["TRANSITION"],n,1,w.min_bars,"TWO_SIDED",True),
        "ShortLivedRegimeRate":ratio(counts["short_lived"],counts["completed_episodes"],1,5,"UPPER",True),
        # Raw values available, but DF01 does not settle what constitutes five
        # completed opportunities for these bar-normalized metrics.
        "ProtectedTurnover":ratio(counts["promotions"],counts["trend_bars"],1000,5,"TWO_SIDED",pending=True),
        "MissingProtectedRate":ratio(counts["missing_protected_bars"],counts["eligible_protected_bars"],1,5,"UPPER",True,pending=True),
    }|{f"EventDensity/{k}":ratio(v,n,1000,w.min_bars,"TWO_SIDED") for k,v in event_counts.items()}
    delays_out=delay_metrics(delays);iqr=delays_out.pop("ConfirmationDelayIQR");rates.update(delays_out)
    return {"window":asdict(w),"counts":dict(counts),"regimes":dict(regime_counts),"events":dict(event_counts),"episodes":episodes,
            "first_nonindeterminate_scored_index_by_island":first_regimes,"delay_iqr":iqr,"hard_blocker":bool(counts["direct_flips_full_replay"]),"metrics":rates}
