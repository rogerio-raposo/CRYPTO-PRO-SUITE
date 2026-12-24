"""Independent conditional audit of SWING/RANGE/PROTECTED lifecycle.

Uses confirmed swings, prior regime and protected snapshots as input; does NOT
certify those inputs as true. Approved special reference returns are required.
"""
from collections import defaultdict,Counter
from decimal import Decimal as D
from dataclasses import dataclass
from d1_swings import wilder_atr

@dataclass
class Ref:
    rid:str; kind:str; price:D; buffer:D; activation:int
    state:str="ACTIVE"
    breached:bool=False
    broken_at:int|None=None

def audit(candles,island,b):
    b=D(b); atr=wilder_atr(candles,14)
    events=defaultdict(list); confirms=defaultdict(list); changes=defaultdict(list); actions=defaultdict(list)
    for e in island["events"]: events[e["bar_index"]].append(e)
    for s in island["swings"]: confirms[s["confirmation_index"]].append(s)
    for r in island["regime_changes"]: changes[r["bar_index"]].append(r)
    for p in island["protected_swings"]: actions[p["bar_index"]].append(p)
    refs={}; latest={}; ranges={}; history=defaultdict(list); ps=None
    expected=[]; actual=[]; diagnostics=[]; issues=[]; pending_range=[]; pending_ps=[]
    def token(i,r,kind):return (i,r.rid,kind,r.kind,r.price,r.buffer)
    def pc(r,c):return c>r.price+r.buffer if r.kind=="HIGH" else c<r.price-r.buffer
    def wick(r,h,l):return h>r.price if r.kind=="HIGH" else l<r.price
    def return_cross(r,c):return c<r.price-r.buffer if r.kind=="HIGH" else c>r.price+r.buffer
    def buffer(i):return D(0) if b==0 else None if atr[i] is None else b*atr[i]
    def note_reentry(r,i,c,label):
        if r.broken_at is not None and i>r.broken_at and return_cross(r,c):
            expected.append(token(i,r,"RECLAIM"))
            diagnostics.append(dict(bar=i,reference_id=r.rid,kind=label))
            return True
        return False
    for i,candle in enumerate(candles):
        h,l,c=(D(candle[k]) for k in ("high","low","close"))
        for e in events[i]:
            if e["timestamp_us"]!=candle["interval_end_us"]: issues.append("EVENT_TIMESTAMP")
            if e["reference_id"].startswith(("SW-","RANGE-","PROTECTED-")):
                actual.append((i,e["reference_id"],e["event_type"],e["reference_kind"],D(e["reference_price"]),D(e["buffer"])))
            else: issues.append("UNKNOWN_REFERENCE")
        prior=island["regime_by_bar"][i-1] if i else "INDETERMINATE"
        # A later strict close through a broken special reference is required once.
        pending_range=[r for r in pending_range if not note_reentry(r,i,c,"POST_RANGE_EXIT_RETURN")]
        pending_ps=[r for r in pending_ps if not note_reentry(r,i,c,"POST_PROTECTED_BREAK_RETURN")]
        protected_broken=False
        protected_swing=None if ps is None else (ps.kind,ps.rid.split("-")[2])
        if ps is not None and i>ps.activation:
            if pc(ps,c):
                expected.append(token(i,ps,"COUNTER_STRUCTURAL_BREAK")); ps.broken_at=i
                pending_ps.append(ps); protected_broken=True
                for r in refs.values():
                    if (r.kind,r.rid.split("-")[2])==protected_swing and r.broken_at is None:
                        r.state="RETIRED"
                ps=None; prior="TRANSITION"
            elif wick(ps,h,l) and not ps.breached:
                expected.append(token(i,ps,"BREACH"));ps.breached=True
                diagnostics.append(dict(bar=i,reference_id=ps.rid,kind="PROTECTED_WICK_ONLY"))
        for r in refs.values():
            if r.state=="BROKEN" and i>r.broken_at and return_cross(r,c):
                expected.append(token(i,r,"RECLAIM"));r.state="RECLAIMED"
        for r in list(latest.values())+list(ranges.values()):
            if r.state!="ACTIVE" or i<=r.activation:continue
            if r.rid.startswith("SW-") and protected_swing==(r.kind,r.rid.split("-")[2]):continue
            if pc(r,c):
                kind="PCSB"
                if r.rid.startswith("SW-") and ((prior=="TREND_UP" and r.kind=="HIGH") or (prior=="TREND_DOWN" and r.kind=="LOW")):kind="CONTINUATION_BREAK"
                expected.append(token(i,r,kind));r.state="BROKEN";r.broken_at=i
                if r.rid.startswith("RANGE-"):
                    pending_range.append(r)
            elif wick(r,h,l) and not r.breached:
                expected.append(token(i,r,"BREACH"));r.breached=True
        # Reconstruct confirmed reference activations, not from emitted events.
        for s in sorted(confirms[i],key=lambda x:(x["extremum_index"],x["kind"])):
            kind=s["kind"];history[kind].append(s)
            if kind in latest and latest[kind].state=="ACTIVE":latest[kind].state="RETIRED"
            buf=buffer(i)
            if buf is not None:
                rid=f'SW-{kind}-{s["extremum_index"]}-{i}'
                r=Ref(rid,kind,D(s["price"]),buf,i);refs[rid]=r;latest[kind]=r
        for ch in changes[i]:
            if ch["new_regime"]!="RANGE":ranges={}
            elif ch["previous_regime"]!="RANGE":
                buf=buffer(i)
                if buf is not None and all(len(history[k])>=2 for k in ("HIGH","LOW")):
                    ranges={k:Ref(f"RANGE-{k}-{i}",k,(max if k=="HIGH" else min)(D(s["price"]) for s in history[k][-2:]),buf,i) for k in ("HIGH","LOW")}
        for p in actions[i]:
            if p["timestamp_us"]!=candle["interval_end_us"]:issues.append("PS_TIMESTAMP")
            if p["action"].startswith("CLEAR:"):ps=None
            elif p["action"].startswith("PROMOTE:"):
                match=[s for s in history[p["kind"]] if s["extremum_index"]==p["extremum_index"] and s["confirmation_index"]<i]
                if not match or D(match[0]["price"])!=D(p["price"]) or buffer(i)!=D(p["buffer"]):issues.append("INVALID_PS_PROMOTION")
                ps=Ref(f'PROTECTED-{p["kind"]}-{p["extremum_index"]}-{i}',p["kind"],D(p["price"]),D(p["buffer"]),i)
    def serial(x):return [x[0],x[1],x[2],x[3],str(x[4]),str(x[5])]
    missing=list((Counter(expected)-Counter(actual)).elements())
    extra=list((Counter(actual)-Counter(expected)).elements())
    return dict(expected=len(expected),actual=len(actual),missing=[serial(x) for x in missing],extra=[serial(x) for x in extra],issues=issues,diagnostics=diagnostics)
