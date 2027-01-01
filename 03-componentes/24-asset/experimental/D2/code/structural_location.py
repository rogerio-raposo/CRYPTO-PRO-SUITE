"""CP148 conditional synthetic geometry, not formal P2 or a zone generator."""
from dataclasses import dataclass, asdict, replace
from decimal import Decimal
from fractions import Fraction
import json
import re
from replay import canonical_json_bytes, sha256_bytes

SCHEMA = "D2-CONDITIONAL-CANDIDATE-1"
DURATION = {"1h":3600000000,"4h":14400000000,"1d":86400000000}
COMPLETE = "COMPLETE_FOR_SUPPLIED_SCOPE"

class InputError(ValueError):
    pass

def require(ok, message):
    if not ok:
        raise InputError(message)

def name(x):
    return type(x) is str and bool(x) and x.strip()==x

def names(v):
    require(isinstance(v,(list,tuple)) and all(name(x) for x in v),"invalid identifiers")
    return sorted(set(v))

def ts(x):
    require(type(x) is int and x>=0,"invalid UTC timestamp")
    return x

def digest(x):
    return sha256_bytes(canonical_json_bytes(x))

def exact(v):
    require(type(v) in (str,int,Decimal),"exact decimal required")
    if isinstance(v,str):
        require(re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?",v) is not None,"malformed decimal")
    d=Decimal(v)
    require(d.is_finite(),"nonfinite price")
    return Fraction(d)

def positive(v):
    x=exact(v)
    require(x>0,"nonpositive price")
    return x

def decimal(x):
    x=Fraction(x); n=abs(x.numerator); d=x.denominator; a=b=0
    while d%2==0:d//=2;a+=1
    while d%5==0:d//=5;b+=1
    require(d==1,"nonterminating raw value")
    k=max(a,b);n*=2**(k-a)*5**(k-b)
    s=str(n).zfill(k+1)
    return ("-" if x<0 else "") + ((s[:-k]+"."+s[-k:]).rstrip("0").rstrip(".") if k else s)

def ratio(x):
    x=Fraction(x);q,r=divmod(abs(x.numerator)*10**12,x.denominator)
    q+=int(2*r>x.denominator or (2*r==x.denominator and q%2))
    return ("-" if x<0 and q else "")+f"{q//10**12}.{q%10**12:012d}"

@dataclass(frozen=True)
class Identity:
    instrument:str;venue:str;market:str;base:str;quote:str;price_unit:str
    timeframe:str;source:str;source_regime:str;dataset:str;data_version:str;island:str
    def __post_init__(self):
        require(all(name(x) for x in asdict(self).values()),"ambiguous identity")
        require(self.timeframe in DURATION and self.price_unit==self.quote+"/"+self.base,"unit/timeframe")

@dataclass(frozen=True)
class Profile:
    experiment:str;method:str;code:str;parameter:str
    def __post_init__(self):
        require(all(name(x) for x in asdict(self).values()),"profile missing")

@dataclass(frozen=True)
class State:
    profile:Profile
    identity:Identity|None=None
    end:int|None=None
    detection:int|None=None
    scenario_key:tuple|None=None
    initial_json:str|None=None
    map_key:tuple|None=None
    blocked_map:tuple|None=None
    last_output_hash:str|None=None
    def snapshot(self):
        return {"schema":SCHEMA,**asdict(self)}
    @classmethod
    def restore(cls,value,profile,identity,scenario_key,map_key):
        require(value.get("schema")==SCHEMA and value.get("profile")==asdict(profile),"snapshot profile")
        require(value.get("identity")== (asdict(identity) if identity else None),"snapshot identity")
        def tup(k):return tuple(value[k]) if value[k] is not None else None
        require(tup("scenario_key")==scenario_key and tup("map_key")==map_key,"snapshot map/scenario")
        s=cls(profile,identity,value["end"],value["detection"],tup("scenario_key"),
              value["initial_json"],tup("map_key"),tup("blocked_map"),value["last_output_hash"])
        if identity is None:
            require(s==cls(profile),"nonempty initial snapshot")
        else:
            require(ts(s.end)>0 and ts(s.detection)>=s.end and s.end%DURATION[identity.timeframe]==0,"snapshot time")
            require(name(s.last_output_hash),"snapshot hash missing")
        if s.initial_json is not None:
            ini=json.loads(s.initial_json)
            require(ini["as_of"]<=s.detection and ini["scenario_key"]==list(s.scenario_key),"initial binding")
        return s

def map_for(revisions,t):
    """Trusted synthetic adapter: only currently visible revision, future IDs hidden."""
    eligible=[m for m in revisions if ts(m["detected_at"])<=t and ts(m["as_of"])<=t]
    if not eligible:return None
    latest=max((m["detected_at"],m["revision"]) for m in eligible)
    selected=[m for m in eligible if (m["detected_at"],m["revision"])==latest]
    require(len(selected)==1,"ambiguous map revision")
    m=selected[0]
    return {**m,"zones":[z for z in m["zones"] if ts(z["detected_at"])<=t],
            **({"range":None} if m.get("range") and ts(m["range"]["detected_at"])>t else {})}

def validate_record(r,i,t):
    dur=DURATION[i.timeframe];start=ts(r["open_time_us"]);end=ts(r["interval_end_us"]);ts(t)
    require(start%dur==0 and end-start==dur,"misaligned candle")
    require(r.get("instrument")==i.instrument and r.get("timeframe")==i.timeframe and
            r.get("analysis_island_id")==i.island,"record identity")
    require(type(r.get("complete")) is bool,"missing completeness")
    if not r["complete"] or end>t:return None
    require(r.get("p0_admissible") is True,"P0 blocker")
    o,h,l,c=[positive(r[k]) for k in ("open","high","low","close")]
    require(l<=min(o,c) and h>=max(o,c),"invalid OHLC")
    require(name(r.get("data_origin")) and name(r.get("evidence_ref")),"missing price provenance")
    flags=names(r["quality_flags"])
    require(type(r.get("explicit_gap",False)) is bool,"gap flag")
    return c,flags

def zone_visible(z,t):
    # Adapter must never send future evidence. Known inactive records can be reported.
    d=ts(z["detected_at"]);vf=ts(z["valid_from"]);obs=ts(z["observed_end"])
    require(obs<=d<=t,"future/invalid zone evidence")
    vu=z.get("valid_until")
    if vu is not None:require(ts(vu)>vf,"invalid validity")
    require(z["status"] in ("ACTIVE","RETIRED"),"zone status")
    return z["status"]=="ACTIVE" and vf<=t and (vu is None or t<vu)

def bounds(low,high,anchor=None):
    l,u=positive(low),positive(high)
    require(l<u,"invalid bounds")
    if anchor is not None:
        a=positive(anchor);require(l<=a<=u,"anchor outside")
    return l,u

def member_identity(z,m,i):
    require(z["identity"]==asdict(i) and z["horizon"]==m["horizon"],"zone identity/scope")
    tf,isl=z["origin_tf"],z["origin_island"]
    require(tf in DURATION and name(isl),"origin lane")
    if (tf,isl)!=(i.timeframe,i.island):
        require([tf,isl] in m["bindings"],"unbound source timeframe/island")
    require(ts(z["observed_end"])%DURATION[tf]==0,"unfinished origin evidence")

def normalize_map(m,i,t):
    if m is None:return None,[],[],None
    require(m["identity"]==asdict(i),"map identity")
    require(name(m["map_id"]) and type(m["revision"]) is int and m["revision"]>=1
      and name(m["horizon"]) and ts(m["as_of"])<=ts(m["detected_at"])<=t,"map identity/time")
    require(m["status"]=="ACTIVE" and name(m["coverage_description"]) and bool(names(m["evidence"])),"map provenance")
    require(isinstance(m["bindings"],list) and all(isinstance(b,list) and len(b)==2 and b[0] in DURATION and name(b[1]) for b in m["bindings"]),"map bindings")
    require(set(m["coverage"])=={"UP","DOWN"} and all(v in (COMPLETE,"PARTIAL","UNKNOWN") for v in m["coverage"].values()),"coverage")
    require(m["volume_profile"] in ("UNAVAILABLE","CONTEXT_ONLY"),"volume profile")
    seen=set();active=[];inactive=[];all_visible=[]
    for source in m["zones"]:
        z=dict(source)
        require(name(z["zone_id"]) and type(z["revision"]) is int and z["revision"]>=1 and z["zone_id"] not in seen,"duplicate/invalid zone")
        seen.add(z["zone_id"])
        is_active=zone_visible(z,t)
        member_identity(z,m,i)
        require(z["family"] in ("R1","R2","R3","R4") and z["hierarchy"] in ("Primary","Secondary","Tactical"),"family/hierarchy")
        require(type(z["protected_swing"]) is bool and (not z["protected_swing"] or (z["family"]=="R1" and z["hierarchy"]=="Primary")),"protected priority")
        require(all(name(z[x]) for x in ("subtype","construction","method_version","width_provenance")) and z["synthetic"] is True,"fixture provenance")
        z["evidence"]=names(z["evidence"]);z["parent_ids"]=names(z["parent_ids"]);z["flags"]=names(z["flags"])
        require(bool(z["evidence"]),"zone evidence")
        l,u=bounds(z["lower"],z["upper"],z["anchor"])
        z.update(lower=decimal(l),upper=decimal(u),anchor=decimal(positive(z["anchor"])))
        all_visible.append(z)
        if is_active:active.append(z)
        else:inactive.append({"zone_id":z["zone_id"],"revision":z["revision"],"reason":"INACTIVE"})
    r=m.get("range")
    if r is not None:
        require(r["identity"]==asdict(i) and r["horizon"]==m["horizon"] and ts(r["observed_end"])<=ts(r["detected_at"])<=t
                and name(r["range_id"]) and bool(names(r["evidence"])),"range provenance")
        l,u=bounds(r["lower"],r["upper"])
        r={**r,"lower":decimal(l),"upper":decimal(u),"evidence":names(r["evidence"])}
    ordered=sorted(all_visible,key=lambda z:z["zone_id"])
    body={**m,"zones":ordered,"range":r,"evidence":names(m["evidence"]),
        "bindings":sorted(m["bindings"])}
    key=(m["map_id"],m["revision"],digest(body))
    return key,sorted(active,key=lambda z:z["zone_id"]),sorted(inactive,key=lambda z:z["zone_id"]),r

def scenario_roles(s,m,i,key,zones,t):
    if s is None:return None,{},False
    require(name(s["scenario_id"]) and s["direction"] in ("UP","DOWN") and name(s["horizon"]) and s["identity"]==asdict(i),"invalid scenario")
    sk=(s["scenario_id"],s["direction"],s["horizon"],digest(asdict(i)))
    if m is not None:
        require(s["map_id"]==key[0] and s["map_revision"]==key[1] and s["horizon"]==m["horizon"],"scenario map mismatch")
    out={};unresolved=False
    for z in zones:
        role=s["roles"].get(z["zone_id"],{"role":"UNRESOLVED","material":None})
        require(role["role"] in ("CONTRARY","SUPPORTIVE","CONTEXT","UNRESOLVED") and
             (role["material"] is None or type(role["material"]) is bool),"invalid role")
        out[z["zone_id"]]=dict(role)
        if z["family"]!="R4" and (role["role"]=="UNRESOLVED" or (role["role"]=="CONTRARY" and role["material"] is None)):
            unresolved=True
    return sk,out,unresolved

def positions(price,zones,roles):
    out=[]
    for z in zones:
        l,u,a=map(exact,(z["lower"],z["upper"],z["anchor"]))
        d=max(l-price,price-u,Fraction(0))
        pos="BELOW" if price<l else "ABOVE" if price>u else "INSIDE"
        contact=("AT_LOWER" if price==l else "AT_UPPER" if price==u else "INTERIOR") if pos=="INSIDE" else None
        out.append({**z,"role":roles.get(z["zone_id"]),"position":pos,"contact":contact,
            "width":decimal(u-l),"anchor_distance":decimal(price-a),"edge_distance":decimal(d),"edge_fraction":ratio(d/price)})
    return out

def overlays(pos,key):
    ordered=sorted(pos,key=lambda z:(exact(z["lower"]),exact(z["upper"]),z["zone_id"]))
    groups=[]
    for z in ordered:
        if not groups or exact(z["lower"])>max(exact(x["upper"]) for x in groups[-1]):
            groups.append([])
        groups[-1].append(z)
    out=[]
    for g in groups:
        if len(g)<2:continue
        leaves=sorted(g,key=lambda x:x["zone_id"])
        ids=[[z["zone_id"],z["revision"]] for z in leaves]
        out.append({"composite_id":digest({"rule":"CLOSED-OVERLAP-1","scope":list(key),"leaves":ids}),
            "lower":decimal(min(exact(z["lower"]) for z in leaves)),
            "upper":decimal(max(exact(z["upper"]) for z in leaves)),
            "leaves":[{k:z[k] for k in ("zone_id","revision","lower","upper","anchor","family","hierarchy","role","evidence","origin_tf","origin_island","construction")} for z in leaves]})
    return out

def room(price,pos,direction,coverage,unresolved,reason=None):
    out={"room":None,"room_fraction":None,"reason":reason,"known_distance":None,"closest":[]}
    if reason:return out
    candidates=[]
    for z in pos:
        role=z["role"]; l,u=exact(z["lower"]),exact(z["upper"])
        if z["family"]=="R4" or not role or role["role"]!="CONTRARY" or role["material"] is not True:continue
        if direction=="UP" and u<price or direction=="DOWN" and l>price:continue
        d=max(Fraction(0),l-price if direction=="UP" else price-u)
        candidates.append((d,z))
    if candidates:
        d=min(x[0] for x in candidates)
        out["known_distance"]=decimal(d)
        out["closest"]=[{k:z[k] for k in ("zone_id","revision","lower","upper","hierarchy","family","evidence")} |
            {"boundary":None if d==0 else z["lower" if direction=="UP" else "upper"],"inside":d==0}
            for dist,z in candidates if dist==d]
    if unresolved:out["reason"]="UNRESOLVED_REFERENCE"
    elif coverage!=COMPLETE:out["reason"]="INCOMPLETE_MAP"
    elif not candidates:out["reason"]="NO_REFERENCE_IN_SCOPE"
    else:
        out.update(room=decimal(d),room_fraction=ratio(d/price),reason="OK")
    return out

def consume(state,r,i,t,m=None,s=None):
    validated=validate_record(r,i,t)
    if validated is None:return state,None
    price,flags=validated
    start,end=r["open_time_us"],r["interval_end_us"]
    require(state.end is None or (start>=state.end and t>=state.detection),"duplicate/overlap/nonmonotonic")
    key,zones,inactive,ran=normalize_map(m,i,t)
    boundary=state.end is not None and (state.identity!=i or start!=state.end or r.get("explicit_gap",False))
    blocked=state.blocked_map
    if boundary and state.map_key is not None:blocked=state.map_key
    if key is not None and blocked is not None and key[:2]!=blocked[:2]:blocked=None
    if key is not None and blocked is not None:
        m=None;key=None;zones=[];inactive=[];ran=None
    if state.map_key and key and state.map_key[0]==key[0]:
        require(key[1]>=state.map_key[1],"map revision regression")
    if state.map_key and key and state.map_key[:2]==key[:2] and state.map_key!=key:
        # Temporal eligibility may change even at same source revision; bind effective digest,
        # do not interpret as unchanged map for delta. Conflicting same revision content
        # is not accepted; caller must publish a new revision on visibility change.
        raise InputError("map revision content changed without revision")
    sk,roles,unresolved=scenario_roles(s,m,i,key,zones,t)
    if state.scenario_key and sk and state.scenario_key[0]==sk[0]:
        require(sk==state.scenario_key,"immutable scenario changed")
    pos=positions(price,zones,roles)
    coverage=m["coverage"][s["direction"]] if m and s else None
    unavailable="NO_MAP" if m is None else "NO_SCENARIO" if s is None else None
    current=room(price,pos,s["direction"] if s else None,coverage,unresolved,unavailable)
    rolehash=digest(roles)
    initial=state.initial_json if sk is not None and state.scenario_key==sk else None
    marker=s.get("confirmation") if s else None
    if initial is None and marker is not None:
        at=ts(marker["time"])
        require(name(marker["observation_id"]),"confirmation provenance")
        if at<=t:
            v=positive(marker["price"])
            on_time=at==end==t and marker["observation_id"]==r["evidence_ref"] and v==price
            initial=canonical_json_bytes({"scenario_key":list(sk),"as_of":at,
                "price":decimal(v),"map_key":list(key) if key and on_time else None,"roles_hash":rolehash if on_time else None,
                "room":current["room"] if on_time else None,"reason":current["reason"] if on_time else "CONFIRMATION_NOT_OBSERVED",
                "closest":current["closest"] if on_time else []}).decode()
    ini=json.loads(initial) if initial else None
    comparable=bool(ini and ini["room"] is not None and current["room"] is not None
                    and not boundary and key and ini["map_key"]==list(key) and ini["roles_hash"]==rolehash)
    output={"schema":SCHEMA,"profile":asdict(state.profile),"identity":asdict(i),"price":decimal(price),
        "open_time_us":start,"interval_end_us":end,"replay_timestamp_us":t,"evidence_ref":r["evidence_ref"],"data_origin":r["data_origin"],
        "quality_flags":flags,"p0_admissible":True,"scenario_key":list(sk) if sk else None,"map_key":list(key) if key else None,
        "map_evidence":names(m["evidence"]) if m else [],"coverage_description":m["coverage_description"] if m else None,"coverage":coverage,"positions":pos,"inactive":inactive,
        "overlays":overlays(pos,key) if key else [],"range":ran,"range_coordinate":ratio((price-exact(ran["lower"]))/(exact(ran["upper"])-exact(ran["lower"]))) if ran else None,
        "range_reason":"OK" if ran else "NO_RANGE_REFERENCE","current":current,"initial":ini,
        "initial_reason":ini["reason"] if ini else "NO_CONFIRMATION","compare_reason":"OK" if comparable else "NOT_COMPARABLE",
        "delta":decimal(exact(current["room"])-exact(ini["room"])) if comparable else None,
        "boundary":boundary,"volume_profile":m["volume_profile"] if m else None}
    nextstate=replace(state,identity=i,end=end,detection=t,scenario_key=sk,initial_json=initial,
        map_key=key or state.map_key,blocked_map=blocked,last_output_hash=digest(output))
    if sk is None and state.identity==i:
        nextstate=replace(nextstate,scenario_key=state.scenario_key,initial_json=state.initial_json)
    return nextstate,output

def checkpoint(replay,state):
    require(replay.replay_timestamp_us==state.detection,"checkpoint clock")
    body=replay.checkpoint(state.snapshot())
    return {"body":body,"sha256":digest(body)}

def restore(replay,envelope,profile,identity,scenario_key,map_key,expected_offset,expected_hash):
    body=envelope["body"]
    require(envelope["sha256"]==expected_hash==digest(body) and type(expected_offset) is int
            and body["next_batch_index"]==expected_offset,"checkpoint hash/offset")
    s=State.restore(body["module_state"],profile,identity,scenario_key,map_key)
    require(s.detection==body["replay_timestamp_us"],"checkpoint clock")
    replay.restore(body)
    return s
