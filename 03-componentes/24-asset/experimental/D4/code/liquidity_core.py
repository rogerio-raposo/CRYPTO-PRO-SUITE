"""CP150 conditional D4 geometry; offline artificial inputs only."""
from dataclasses import dataclass, asdict, replace
from decimal import Decimal
from fractions import Fraction
import re
from replay import canonical_json_bytes, sha256_bytes

SCHEMA="D4-CONDITIONAL-CANDIDATE-1"
DURATION={"1h":3600000000,"4h":14400000000,"1d":86400000000}
COMPLETE="COMPLETE_FOR_SUPPLIED_SCOPE"

class InputError(ValueError): pass

def require(ok,msg):
    if not ok: raise InputError(msg)

def name(x): return type(x) is str and bool(x) and x.strip()==x
def names(x):
    require(isinstance(x,(tuple,list)) and all(name(a) for a in x),"identifiers")
    return sorted(set(x))
def ts(x):
    require(type(x) is int and x>=0,"timestamp")
    return x
def digest(x): return sha256_bytes(canonical_json_bytes(x))
def exact(x):
    require(type(x) in (str,int,Decimal),"exact decimal")
    if type(x) is str: require(re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?",x) is not None,"decimal syntax")
    d=Decimal(x); require(d.is_finite(),"finite decimal")
    return Fraction(d)
def positive(x):
    p=exact(x); require(p>0,"positive price"); return p
def decimal(x):
    x=Fraction(x); n=abs(x.numerator); d=x.denominator; a=b=0
    while d%2==0: d//=2; a+=1
    while d%5==0: d//=5; b+=1
    require(d==1,"nonterminating raw decimal")
    k=max(a,b); n*=2**(k-a)*5**(k-b); s=str(n).zfill(k+1)
    return ("-" if x<0 else "")+((s[:-k]+"."+s[-k:]).rstrip("0").rstrip(".") if k else s)
def ratio(x):
    x=Fraction(x); q,r=divmod(abs(x.numerator)*10**12,x.denominator)
    q+=int(2*r>x.denominator or (2*r==x.denominator and q%2))
    return ("-" if x<0 and q else "")+f"{q//10**12}.{q%10**12:012d}"

@dataclass(frozen=True)
class Identity:
    instrument:str; venue:str; market:str; base:str; quote:str; price_unit:str
    timeframe:str; source:str; source_regime:str; dataset:str; data_version:str; island:str
    def __post_init__(self):
        require(all(name(v) for v in asdict(self).values()),"identity")
        require(self.timeframe in DURATION and self.price_unit==self.quote+"/"+self.base,"unit/timeframe")
@dataclass(frozen=True)
class Profile:
    experiment:str; method:str; code:str; parameter:str
    def __post_init__(self): require(all(name(v) for v in asdict(self).values()),"profile")
@dataclass(frozen=True)
class State:
    profile:Profile
    identity:Identity|None=None
    end:int|None=None
    close:str|None=None
    detection:int|None=None
    map_key:tuple|None=None
    blocked_map:tuple|None=None
    last_output_hash:str|None=None
    def snapshot(self): return {"schema":SCHEMA,**asdict(self)}
    @classmethod
    def restore(cls,v,p,i,m):
        require(v["schema"]==SCHEMA and v["profile"]==asdict(p),"profile/schema")
        require(v["identity"]==(asdict(i) if i else None),"identity")
        def tup(k): return tuple(v[k]) if v[k] is not None else None
        require(tup("map_key")==m,"map")
        s=cls(p,i,v["end"],v["close"],v["detection"],tup("map_key"),tup("blocked_map"),v["last_output_hash"])
        if i is None: require(s==cls(p),"nonempty initial state")
        else:
            require(ts(s.end)>0 and ts(s.detection)>=s.end and s.end%DURATION[i.timeframe]==0,"state clock")
            positive(s.close); require(name(s.last_output_hash),"output hash")
        return s

def record(r,i,t):
    start,end=ts(r["open_time_us"]),ts(r["interval_end_us"]); ts(t)
    d=DURATION[i.timeframe]
    require(start%d==0 and end-start==d,"interval")
    require(r["instrument"]==i.instrument and r["timeframe"]==i.timeframe and r["analysis_island_id"]==i.island,"record lane")
    require(type(r["complete"]) is bool,"completeness")
    if not r["complete"] or end>t:return None
    require(r["p0_admissible"] is True,"P0 blocked")
    o,h,l,c=(positive(r[k]) for k in ("open","high","low","close"))
    require(l<=min(o,c) and h>=max(o,c),"OHLC")
    require(name(r["data_origin"]) and name(r["evidence_ref"]) and type(r.get("explicit_gap",False)) is bool,"provenance/gap")
    return o,h,l,c,names(r["quality_flags"])

def visible_map(revisions,start,end):
    """Trusted fixture adapter; prior map frozen. Visible later withdrawal invalidates affected prior leaves."""
    require(ts(start)<ts(end),"adapter interval")
    for m in revisions:
        if ts(m["detected_at"])<=end:
            require(ts(m["as_of"])<=m["detected_at"] and type(m["revision"]) is int and m["revision"]>=1,"visible map time/revision")
    prior=[m for m in revisions if ts(m["detected_at"])<=start and ts(m["as_of"])<=start]
    late=[]
    for m in revisions:
        if ts(m["detected_at"])>end or ts(m["as_of"])>end:continue
        for z in m["zones"]:
            available=max(ts(m["detected_at"]),ts(z["detected_at"]))
            if start<available<=end:
                late.append({"map_id":m["map_id"],"map_revision":m["revision"],"zone_id":z["zone_id"],"revision":z["revision"],"available_at":available,"reason":"LATE_TO_CANDLE"})
    late=sorted(late,key=lambda z:(z["map_id"],z["map_revision"],z["zone_id"],z["revision"]))
    if not prior:return None,(),late
    maxkey=max((m["detected_at"],m["revision"]) for m in prior)
    found=[m for m in prior if (m["detected_at"],m["revision"])==maxkey]
    require(len(found)==1,"ambiguous freeze")
    m=found[0]
    leaves=[z for z in m["zones"] if ts(z["detected_at"])<=start]
    frozen={**m,"zones":leaves}
    affected=set()
    def comparable(z):
        return {k:names(v) if k in ("evidence","parent_ids") else v for k,v in z.items() if k!="map_revision"}
    for later in revisions:
        if not start<ts(later["detected_at"])<=end: continue
        if later["map_id"]!=m["map_id"]:continue
        require(later["revision"]>m["revision"] and later["identity"]==m["identity"] and later["horizon"]==m["horizon"],"revision or identity conflict")
        # Explicit revisions in this synthetic adapter are authoritative replacements.
        visible=[z for z in later["zones"] if ts(z["detected_at"])<=end]
        new={z["zone_id"]:z for z in visible}
        require(len(new)==len(visible),"ambiguous later revision")
        for z in leaves:
            if later["status"]!="ACTIVE" or later["coverage"]!=m["coverage"] or (new.get(z["zone_id"]) is None or comparable(new[z["zone_id"]])!=comparable(z)):
                affected.add(z["zone_id"])
    return frozen,tuple(sorted(affected)),late

def normalize_map(m,i,start,end):
    if m is None:return None,[],[]
    require(m["identity"]==asdict(i) and name(m["horizon"]) and name(m["map_id"]),"map identity")
    require(type(m["revision"]) is int and m["revision"]>=1 and ts(m["as_of"])<=ts(m["detected_at"])<=start,"map freeze")
    require(m["status"]=="ACTIVE" and m["coverage"] in (COMPLETE,"PARTIAL","UNKNOWN") and name(m["coverage_description"]) and bool(names(m["evidence"])),"map provenance/coverage")
    all_leaves=[];eligible=[];inactive=[];seen=set()
    for source in m["zones"]:
        z=dict(source); zid=z["zone_id"]
        require(name(zid) and zid not in seen and type(z["revision"]) is int and z["revision"]>=1,"duplicate/invalid leaf")
        seen.add(zid)
        require(z["identity"]==asdict(i) and z["horizon"]==m["horizon"] and z["map_id"]==m["map_id"] and z["map_revision"]==m["revision"],"leaf binding")
        require(z["synthetic"] is True and z["class"]=="Proxy" and name(z["derivation"]) and name(z["width_provenance"]),"proxy provenance")
        require(z["subtype"] in ("PRIOR_HIGH","PRIOR_LOW","EQUAL_HIGHS","EQUAL_LOWS","STRUCTURAL_CLUSTER","RANGE_EXTREME") and z["side"] in ("UPPER","LOWER"),"subtype/side")
        require(not (z["subtype"] in ("PRIOR_HIGH","EQUAL_HIGHS") and z["side"]!="UPPER" or z["subtype"] in ("PRIOR_LOW","EQUAL_LOWS") and z["side"]!="LOWER"),"inconsistent side")
        obs,det,vf=ts(z["observed_end"]),ts(z["detected_at"]),ts(z["valid_from"])
        require(obs<=det<=start and obs%DURATION[i.timeframe]==0,"noncausal leaf")
        vu=z["valid_until"]
        if vu is not None:require(ts(vu)>vf,"validity")
        require(z["status"] in ("ACTIVE","RETIRED"),"leaf status")
        l,u,a=map(positive,(z["lower"],z["upper"],z["anchor"]))
        require(l<u and l<=a<=u,"bounds/anchor")
        z.update(lower=decimal(l),upper=decimal(u),anchor=decimal(a),evidence=names(z["evidence"]),parent_ids=names(z["parent_ids"]))
        require(bool(z["evidence"]),"leaf evidence");all_leaves.append(z)
        if z["status"]!="ACTIVE" or vf>start or (vu is not None and vu<=end):
            inactive.append({"zone_id":zid,"revision":z["revision"],"reason":"NOT_ACTIVE_THROUGH_CLOSE"})
        else: eligible.append(z)
    key=(m["map_id"],m["revision"],digest({**m,"evidence":names(m["evidence"]),"zones":sorted(all_leaves,key=lambda z:z["zone_id"])}))
    return key,sorted(eligible,key=lambda z:z["zone_id"]),sorted(inactive,key=lambda z:z["zone_id"])

def geometry(z,o,h,l,c,prev):
    lo,hi=exact(z["lower"]),exact(z["upper"]); up=z["side"]=="UPPER"
    b,f=(hi,lo) if up else (lo,hi)
    x=h-b if up else b-l; q=c-b if up else b-c
    p=max(Fraction(0),x)
    breach="BREACH_GEOMETRY" if x>0 else "TOUCH_OUTER" if x==0 else "NO_BREACH"
    relation=("CLOSE_BEYOND" if q>0 else "AT_OUTER" if q==0 else "AT_PROXIMAL" if c==f else "PAST_PROXIMAL" if (c<f if up else c>f) else "INSIDE_ZONE")
    candidate=False; reasons=[]
    if x<=0: reasons=[breach]
    elif q>0: reasons=["CLOSE_BEYOND"]
    else:
        if (o>b if up else o<b): reasons.append("START_BEYOND")
        if prev is not None and (prev>b if up else prev<b): reasons.append("PRIOR_BEYOND")
        if not reasons and prev is None: candidate=None; reasons=["NO_CONTIGUOUS_PREDECESSOR"]
        elif not reasons: candidate=True; reasons=["SWEEP_GEOMETRY_CANDIDATE"]
    return {**z,"geometry_class":"Derived","liquidity_class":"Proxy","outward_boundary":decimal(b),
        "proximal_boundary":decimal(f),"x":decimal(x),"p":decimal(p),"q":decimal(q),"penetration_fraction":ratio(p/b),
        "breach":breach,"close_relation":relation,"sweep_candidate":candidate,"reasons":reasons}

def movement(o,h,l,c,prev):
    d=c-o; ran=h-l
    return {"class":"Derived","body":decimal(d),"magnitude":decimal(abs(d)),"range":decimal(ran),
        "body_fraction":ratio(abs(d)/ran) if ran else None,"body_fraction_reason":"OK" if ran else "ZERO_RANGE",
        "body_direction":"UP" if d>0 else "DOWN" if d<0 else "FLAT",
        "close_displacement":decimal(c-prev) if prev is not None else None,
        "close_fraction":ratio((c-prev)/prev) if prev is not None else None,
        "open_jump":decimal(o-prev) if prev is not None else None,
        "close_reason":"OK" if prev is not None else "NO_CONTIGUOUS_PREDECESSOR"}

def consume(st,r,i,t,m=None,withdrawn=(),late=()):
    vals=record(r,i,t)
    if vals is None:return st,None
    o,h,l,c,flags=vals;start,end=r["open_time_us"],r["interval_end_us"]
    require(st.end is None or (start>=st.end and t>=st.detection),"nonmonotonic")
    boundary=st.end is not None and (st.identity!=i or start!=st.end or r.get("explicit_gap",False))
    prev=exact(st.close) if st.end is not None and not boundary else None
    key,zones,inactive=normalize_map(m,i,start,end)
    late=list(late)
    require(all(set(z)=={"map_id","map_revision","zone_id","revision","available_at","reason"} and name(z["map_id"]) and name(z["zone_id"]) and type(z["revision"]) is int and z["revision"]>=1
       and type(z["map_revision"]) is int and z["map_revision"]>=1 and start<ts(z["available_at"])<=end
       and z["reason"]=="LATE_TO_CANDLE" for z in late),"late metadata")
    late=sorted(late,key=lambda z:(z["map_id"],z["map_revision"],z["zone_id"],z["revision"]))
    w=names(withdrawn);require(set(w)<=({z["zone_id"] for z in zones}|{z["zone_id"] for z in inactive}),"unknown withdrawal")
    blocked=st.blocked_map
    if boundary and st.map_key is not None:blocked=st.map_key
    if key is not None and blocked is not None and key[:2]!=blocked[:2]:blocked=None
    if key is not None and blocked is not None:
        key=None;m=None;zones=[];inactive=[];w=[]
    if st.map_key and key and st.map_key[0]==key[0]:
        require(key[1]>=st.map_key[1],"map revision regression")
        if key[1]==st.map_key[1]:require(key==st.map_key,"map content changed")
    emitted=[]
    for z in zones:
        if z["zone_id"] in w:
            inactive.append({"zone_id":z["zone_id"],"revision":z["revision"],"reason":"WITHDRAWN_WITHIN_CANDLE"})
        else:emitted.append(geometry(z,o,h,l,c,prev))
    sides={z["side"] for z in emitted if z["sweep_candidate"] is True}
    reason="NO_MAP" if m is None else "NO_SUPPLIED_REFERENCE" if not emitted and not inactive else "NO_ELIGIBLE_REFERENCE" if not emitted else "CONDITIONAL_GEOMETRY"
    output={"schema":SCHEMA,"profile":asdict(st.profile),"identity":asdict(i),"open_time_us":start,"interval_end_us":end,
        "replay_timestamp_us":t,"evidence_ref":r["evidence_ref"],"data_origin":r["data_origin"],"quality_flags":flags,"p0_admissible":True,
        "ohlc":dict(zip(("open","high","low","close"),map(decimal,(o,h,l,c)))),"price_evidence_class":"Observed",
        "map_key":list(key) if key else None,"coverage":m["coverage"] if m else None,"coverage_description":m["coverage_description"] if m else None,
        "map_evidence":names(m["evidence"]) if m else [],"map_reason":reason,"leaves":emitted,"inactive":sorted(inactive,key=lambda z:z["zone_id"]),
        "late_references":late,"two_sided_geometry":len(sides)==2,"intrabar_order":"UNKNOWN","displacement":movement(o,h,l,c,prev),"boundary":boundary,
        "observed_liquidity":"NOT_EVALUATED","model_estimated":"NOT_EVALUATED"}
    return replace(st,identity=i,end=end,close=decimal(c),detection=t,map_key=key or st.map_key,blocked_map=blocked,last_output_hash=digest(output)),output

def checkpoint(replay,st):
    require(replay.replay_timestamp_us==st.detection,"checkpoint clock")
    body=replay.checkpoint(st.snapshot())
    return {"body":body,"sha256":digest(body)}

def restore(replay,env,p,i,m,offset,expected_hash):
    body=env["body"]
    require(env["sha256"]==expected_hash==digest(body) and type(offset) is int and body["next_batch_index"]==offset,"checkpoint hash/offset")
    st=State.restore(body["module_state"],p,i,m)
    require(st.detection==body["replay_timestamp_us"],"restore clock")
    replay.restore(body)
    return st
