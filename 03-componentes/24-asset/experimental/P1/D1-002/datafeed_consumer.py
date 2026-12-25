"""Independent consumer-side verification for D1-002 rehearsal packets.
No production loader, no authorization, no market requests.
"""
from datetime import date,timedelta
from decimal import Decimal as D,localcontext
from hashlib import sha256
from scored_metrics import DAY,TF_US,validate_records
from phase_control_d1002 import EXPERIMENT,scope,canonical,valid_hash,GateError
H=DAY//24

def hash_bytes(data):return sha256(data).hexdigest()
def jsonl(rows):return b"".join(canonical(r) for r in rows)
def require(ok,msg):
    if not ok:raise GateError(msg)
def expected_months(start,end):
    a=date(1970,1,1)+timedelta(days=start//DAY);z=date(1970,1,1)+timedelta(days=end//DAY);p=a.replace(day=1);out=[]
    while p<z:
        m=p.strftime("%Y-%m");out.append({"month":m,"unit":"ms" if m<"2025-01" else "us"});p=(p.replace(day=28)+timedelta(days=4)).replace(day=1)
    return out

def verify_rehearsal_packet(packet,phase,asset,segment):
    m=packet["manifest"];base={k:v for k,v in m.items() if k!="manifest_sha256"}
    require(m.get("experiment")==EXPERIMENT and m.get("mode")=="OFFLINE_REHEARSAL" and m.get("serialization")=="asset-p1-canonical-json-v0.1.0","packet scope/mode")
    require(m.get("manifest_sha256")==hash_bytes(canonical(base)),"manifest digest")
    w=scope(phase).get((asset,"4h",segment));require(w is not None,"source cell outside scope")
    start=w.start_us-90*DAY;end=w.end_us
    plan={"asset":asset,"segment":segment,"phase":phase,"start_us":w.start_us,"end_us":end,
          "prefix_start_us":start,"archives":expected_months(start,end)}
    require(m["plan"]==plan,"source plan mismatch")
    require(len(m["provenance"])==len(plan["archives"]),"archive provenance count")
    for a,q in zip(m["provenance"],plan["archives"]):
        require(a["asset"]==asset and a["month"]==q["month"] and a["source_timestamp_unit"]==q["unit"] and
                valid_hash(a["archive_sha256"]) and valid_hash(a["checksum_document_sha256"]) and type(a["row_count"])==int and a["row_count"]>0,"source provenance mismatch")
    native=packet["native"];require(m["native_sha256"]==hash_bytes(jsonl(native)),"native digest")
    by={};last=None
    version=f"{EXPERIMENT}-{phase}-{asset}-{segment}-REHEARSAL"
    for r in native:
        t=r["open_time_us"];step=1000 if r["source_timestamp_unit"]=="ms" else 1
        unit="ms" if t<1735689600000000 else "us"
        require(type(t)==int and start<=t<end and t%H==0 and (last is None or t>last) and r["interval_end_us"]==t+H and r["instrument"]==asset and r["timeframe"]=="1h"
                and r["source_timestamp_unit"]==unit and r["source_close_time_us"]==t+H-step and r["dataset_version"]==version,"native boundary/unit/identity")
        by[t]=r;last=t
        o,h,l,c,v,q=(D(r[k]) for k in ("open","high","low","close","volume","quote_volume"))
        require(all(x.is_finite() for x in (o,h,l,c,v,q)) and min(o,h,l,c)>0 and h>=max(o,c) and l<=min(o,c) and v>=0 and q>=0,"native OHLCV")
    gaps=[t for t in range(start,end,H) if t not in by];require(m["missing_native_open_times_us"]==gaps,"native gap registry")
    require(set(packet["derived"])==set(TF_US) and set(m["derived"])==set(TF_US),"derived TF scope")
    for tf,step in TF_US.items():
        group=packet["derived"][tf];audit=group["audit"];analytical=group["analytical"];ref=m["derived"][tf]
        require(ref["audit_sha256"]==group["audit_sha256"]==hash_bytes(jsonl(audit)) and ref["analytical_sha256"]==group["analytical_sha256"]==hash_bytes(jsonl(analytical)),"derived digest")
        require(len(audit)==(end-start)//step,"expected target bucket count")
        expected=[];island=0;prev=None
        for t,r in zip(range(start,end,step),audit):
            ns=list(range(t,t+step,H));miss=[i for i in ns if i not in by];obs=[by[i] for i in ns if i in by]
            require(r["instrument"]==asset and r["timeframe"]==tf and r["dataset_version"]==version and r["open_time_us"]==t and r["interval_end_us"]==t+step and r["complete"] is (not miss) and r["missing_native_open_times_us"]==miss and r["observed_native_bars"]==len(obs),"target interval completeness")
            if obs:
                with localcontext() as ctx:
                    vals=[D(x[k]) for x in obs for k in ("volume","quote_volume")]
                    ctx.prec=max(28,max(v.adjusted() for v in vals)-min(v.as_tuple().exponent for v in vals)+len(str(len(vals)))+3)
                    require(D(r["open"])==D(obs[0]["open"]) and D(r["close"])==D(obs[-1]["close"]) and D(r["high"])==max(D(x["high"]) for x in obs) and D(r["low"])==min(D(x["low"]) for x in obs) and D(r["volume"])==sum(D(x["volume"]) for x in obs) and D(r["quote_volume"])==sum(D(x["quote_volume"]) for x in obs) and r["trade_count"]==sum(x["trade_count"] for x in obs),"target aggregation mismatch")
            else:require(all(r[k] is None for k in ("open","high","low","close","volume","quote_volume","trade_count")),"fabricated empty bucket")
            if miss:continue
            if prev is None or t!=prev+step:island+=1
            expected.append(r|{"analysis_island_id":f"{version}-{tf}-I{island:03d}"});prev=t
        require(expected==analytical,"analytical completeness/island mismatch")
        require(group["missing_native_open_times_us"]==gaps and group["status"]==ref["status"]==("GAPS_REQUIRE_ADJUDICATION" if gaps else "COMPLETE"),"gap status mismatch")
        validate_records(analytical,scope(phase)[asset,tf,segment])
    return {"status":"REHEARSAL_VERIFIED_GAPS_UNADJUDICATED" if gaps else "REHEARSAL_VERIFIED",
            "manifest_sha256":m["manifest_sha256"],"missing_native_bars":len(gaps),"formal_access":"DISABLED"}
