"""CP152 candidate transport only: synthetic snapshots, no analytical evaluator."""
from dataclasses import dataclass
import json
from copy import deepcopy
from replay import canonical_json_bytes, sha256_bytes

SCHEMA="ASSET-OUTPUT-CANDIDATE-1"
LABELS={"O1":"Analysis Context","O2":"Technical State","O3":"Systemic Context",
        "O4":"Scenario Layer","O5":"Setup Layer","O6":"Confidence & Limitations"}
AVAIL={"AVAILABLE","NOT_EVALUATED","UNAVAILABLE","NOT_APPLICABLE"}
SUFF={"SUFFICIENT","DEGRADED","INSUFFICIENT","SUSPENDED"}
DIMS={"D1","D2","D2_VOLUME_PROFILE","D3","D4","D4_PROXY","D4_OBSERVED","D4_DERIVATIVES","D4_MODEL_ESTIMATED","D5"}
CONDITIONS={"identity_resolved","canonical_known","ohlc_valid_deep","continuity_adequate",
            "freshness_acceptable","venue_type_pair_preserved","no_unresolved_critical_anomaly"}
LIFECYCLE={"Watch","Developing","Confirmed","Extended","Lapsed","Invalidated","Resolved"}
CLASSES={"Observed","Derived","Proxy","Model-Estimated"}
class InputError(ValueError): pass
def require(ok,msg):
    if not ok:raise InputError(msg)
def name(x):return type(x) is str and bool(x) and x.strip()==x
def ts(x):
    require(type(x) is int and x>=0,"UTC timestamp")
    return x
def ids(x):
    require(type(x) is list and all(name(v) for v in x) and len(x)==len(set(x)),"unique identifiers")
    return sorted(x)
def exact_json(x):
    require(x is None or type(x) in (str,bool,int,list,dict),"noncanonical scalar; use exact decimal string")
    if type(x) is list:
        for a in x:exact_json(a)
    if type(x) is dict:
        require(all(name(k) for k in x),"field identifier")
        for a in x.values():exact_json(a)
def fields(v,keys,what):
    require(type(v) is dict and set(v)==set(keys),what)
def envelope(v):
    fields(v,("availability","reason","value"),"availability envelope")
    require(v["availability"] in AVAIL and name(v["reason"]),"availability/reason")
    require((v["value"] is not None)==(v["availability"]=="AVAILABLE"),"value/availability conflict")
    return v["value"]
def status(v):
    x=envelope(v)
    require(x is None or x in SUFF,"data sufficiency status")
    return x

def context(o):
    fields(o,("analysis_id","asset","instrument","horizon","operation","assessment_at","data_as_of",
        "published_at","identity","method_validation","profile","evidence","canonical","previous_snapshot_id","revision_reason"),"O1")
    require(all(name(o[k]) for k in ("analysis_id","asset","instrument","horizon","operation","profile")),"context identifiers")
    require(ts(o["data_as_of"])<=ts(o["assessment_at"])<=ts(o["published_at"]),"context chronology")
    i=o["identity"]
    fields(i,("canonical_market_id","venue","market_type","instrument","base","quote","price_unit","volume_unit","timeframe",
               "dataset","data_version","source","source_regime","island"),"market identity")
    require(all(name(v) for v in i.values()) and i["instrument"]==o["instrument"] and i["base"]==o["asset"]
           and i["price_unit"]==i["quote"]+"/"+i["base"],"market identity binding")
    m=o["method_validation"]
    require(type(m) is list and bool(m),"method validation scope required")
    scopes=set()
    for v in m:
        fields(v,("scope","status","evidence_ref","restriction"),"method record")
        require(all(name(x) for x in v.values()) and v["scope"] not in scopes,"method scope")
        scopes.add(v["scope"])
    o["method_validation"]=sorted(m,key=lambda v:v["scope"])
    c=o["canonical"]
    fields(c,("effective_from","effective_until","policy","validation_venues","fallback","fallback_reason","source_boundary",
               "gap_class","gap_flags","repair","anomaly_flags"),"canonical metadata")
    require(ts(c["effective_from"])<=o["data_as_of"] and (c["effective_until"] is None or ts(c["effective_until"])>o["data_as_of"]), "canonical effective period")
    require(name(c["policy"]) and c["fallback"] in ("CANONICAL","EQUIVALENT","NON_EQUIVALENT_USABLE","INCOMPATIBLE","UNKNOWN")
            and name(c["fallback_reason"]) and name(c["gap_class"]),"source metadata")
    if c["source_boundary"] is not None:require(ts(c["source_boundary"])<=o["data_as_of"],"future source boundary")
    for k in ("validation_venues","gap_flags","anomaly_flags"):c[k]=ids(c[k])
    require(c["repair"] is None or type(c["repair"]) is dict,"repair metadata")
    ev=o["evidence"];require(type(ev) is list,"evidence registry")
    seen=set()
    for e in ev:
        fields(e,("id","identity","horizon","observation_end","available_at","class","origin","parents"),"evidence")
        require(name(e["id"]) and e["id"] not in seen and e["identity"]==i and e["horizon"]==o["horizon"],"evidence identity/horizon")
        require(ts(e["observation_end"])<=o["data_as_of"] and e["observation_end"]<=ts(e["available_at"])<=o["assessment_at"],"future evidence")
        require(e["class"] in CLASSES and name(e["origin"]),"evidence class/origin")
        e["parents"]=ids(e["parents"]);seen.add(e["id"])
    require(all(set(e["parents"])<=seen and e["id"] not in e["parents"] for e in ev),"evidence parent")
    o["evidence"]=sorted(ev,key=lambda e:e["id"])
    require((o["previous_snapshot_id"] is None and o["revision_reason"] is None) or
            (name(o["previous_snapshot_id"]) and name(o["revision_reason"])),"revision reference")
    return seen

def normalize_claims(groups,o,known):
    # Only generic serialized claim records; no categorical inference.
    for block in ("O2","O3","O4"):
        val=envelope(groups[block])
        if val is None:continue
        require(type(val) is list,"claim collection")
        seen=set()
        for c in val:
            fields(c,("claim_id","subject","horizon","operation","as_of","reading","unit","evidence_ids",
                      "evidence_class","roles","conflicts","confidence","limitations"),"claim record")
            require(all(name(c[k]) for k in ("claim_id","subject","operation","unit")) and c["claim_id"] not in seen and c["horizon"]==o["horizon"],"claim binding")
            seen.add(c["claim_id"])
            require(ts(c["as_of"])<=o["data_as_of"],"future claim")
            reading=envelope(c["reading"]); conf=envelope(c["confidence"])
            require(conf is None or conf in ("C0","C1","C2","C3","C4"),"candidate confidence label")
            require(conf!="C0" or reading is None,"C0 substantive claim")
            c["evidence_ids"]=ids(c["evidence_ids"]);c["limitations"]=ids(c["limitations"])
            require(set(c["evidence_ids"])<=known and (reading is None or bool(c["evidence_ids"])),"claim evidence")
            require(all(e["observation_end"]<=c["as_of"] for e in o["evidence"] if e["id"] in c["evidence_ids"]),"evidence later than claim cutoff")
            require(c["evidence_class"] in CLASSES or c["evidence_class"] is None,"claim evidence class")
            require(type(c["roles"]) is dict and set(c["roles"])<=set(c["evidence_ids"]) and all(v in ("Premise-Defining","Gate Evidence","Supporting","Opposing","Contextual") for v in c["roles"].values()),"roles")
            c["conflicts"]=ids(c["conflicts"]);require(set(c["conflicts"])<={"CFT-1","CFT-2","CFT-3","CFT-4"},"conflict labels")
            # The supplied claim may refer to price-derived proxy only; no relabeling its evidence as observed liquidity.
            if c["subject"] in ("D4_OBSERVED","OBSERVED_LIQUIDITY") and reading is not None:
                require(c["evidence_class"]=="Observed" and all(e["class"]=="Observed" and e["origin"]=="ARTIFICIAL_OBSERVED_LIQUIDITY" for e in o["evidence"] if e["id"] in c["evidence_ids"]),"non-observed liquidity evidence")
        groups[block]["value"]=sorted(val,key=lambda c:c["claim_id"])

def setup(v,o,known):
    val=envelope(v)
    if val is None:
        require(v["reason"]!="NO_SETUP" and v["reason"]!="NO_ACTIVE_SETUP","absence not evaluated")
        return
    fields(val,("coverage","active_assessment","items","transition_log"),"setup collection")
    require(val["coverage"] in ("EVALUATED_SCOPE","KNOWN_PARTIAL"),"setup coverage")
    items=val["items"];require(type(items) is list,"setup items")
    active=False; seen=set()
    for s in items:
        fields(s,("setup_id","family","direction","horizon","origin_scenario_id","premise","method","confirmation_spec","invalidation_spec",
            "validity_rule","resolution_rule","current_assessment","lifecycle","last_assessed_at","evidence_ids","timing","room","csm_ref","confidence"),"setup")
        require(all(name(s[k]) for k in ("setup_id","origin_scenario_id","premise","method","confirmation_spec","invalidation_spec","validity_rule","resolution_rule")) and s["setup_id"] not in seen,"setup identity")
        require(s["family"] in ("F1","F2","F3","F4") and s["direction"] in ("UP","DOWN") and s["horizon"]==o["horizon"] and s["lifecycle"] in LIFECYCLE,"setup scope")
        require(s["current_assessment"] in ("ASSESSED","SUSPENDED","INDETERMINATE"),"assessment meta-state")
        require(ts(s["last_assessed_at"])<=o["data_as_of"],"setup time")
        s["evidence_ids"]=ids(s["evidence_ids"]);require(bool(s["evidence_ids"]) and set(s["evidence_ids"])<=known,"setup evidence")
        for k in ("timing","room","csm_ref","confidence"):envelope(s[k])
        if s["lifecycle"] in ("Watch","Developing","Confirmed","Extended"):active=True
        seen.add(s["setup_id"])
    val["items"]=sorted(items,key=lambda s:s["setup_id"])
    a=val["active_assessment"]
    require(a in ("ACTIVE","NO_ACTIVE_SETUP","INDETERMINATE"),"collection assessment")
    if a=="NO_ACTIVE_SETUP":require(val["coverage"]=="EVALUATED_SCOPE" and not active and all(s["current_assessment"]=="ASSESSED" for s in items),"unverified absence")
    if a=="ACTIVE":require(active and any(s["current_assessment"]=="ASSESSED" and s["lifecycle"] in ("Watch","Developing","Confirmed","Extended") for s in items),"active not verified")
    if v["reason"]=="NO_SETUP":require(a=="NO_ACTIVE_SETUP" and not items,"NO_SETUP requires evaluated empty")
    events=val["transition_log"];require(type(events) is list,"transition log")
    event_ids=set();last=-1
    for e in events:
        fields(e,("event_id","setup_id","from","to","at","evidence_ids"),"event")
        require(name(e["event_id"]) and e["event_id"] not in event_ids and e["setup_id"] in seen and e["from"] in LIFECYCLE and e["to"] in LIFECYCLE,"event identity")
        require(last<=ts(e["at"])<=o["data_as_of"],"event chronology")
        e["evidence_ids"]=ids(e["evidence_ids"]);require(bool(e["evidence_ids"]) and set(e["evidence_ids"])<=known,"event evidence")
        last=e["at"];event_ids.add(e["event_id"])

def limits(v,o,known):
    fields(v,("global_sufficiency","dimensions","necessary_conditions","d3_baseline_valid","d3_degraded_scoped","freshness","limitations"),"O6")
    g=status(v["global_sufficiency"])
    require(type(v["dimensions"]) is dict and set(v["dimensions"])==DIMS,"dimension/class declarations")
    ds={k:status(a) for k,a in v["dimensions"].items()}
    c=v["necessary_conditions"]
    require(type(c) is dict and set(c)==CONDITIONS and all(x is None or type(x) is bool for x in c.values()),"condition declarations")
    require(all(v[k] is None or type(v[k]) is bool for k in ("d3_baseline_valid","d3_degraded_scoped")),"D3 declaration")
    if g=="SUFFICIENT":
        require(all(x is True for x in c.values()) and all(ds[k]=="SUFFICIENT" for k in ("D1","D2","D5")) and
            (v["d3_baseline_valid"] is True or (ds["D3"]=="DEGRADED" and v["d3_degraded_scoped"] is True)),
            "contradictory supplied global SUFFICIENT")
        require(o["canonical"]["fallback"] in ("CANONICAL","EQUIVALENT") and ds["D3"] in ("SUFFICIENT","DEGRADED"),"contradictory scope")
    a=v["freshness"];require(type(a) is list,"freshness records")
    seen=set()
    for f in a:
        fields(f,("operation","horizon","observation_end","ingested_at","last_successful_update","status","policy","reason"),"freshness")
        key=(f["operation"],f["horizon"])
        require(all(name(f[k]) for k in ("operation","horizon","policy","reason")) and key not in seen,"freshness scope")
        seen.add(key)
        end=f["observation_end"]
        if end is not None:require(ts(end)<=o["data_as_of"],"future observation")
        for k in ("ingested_at","last_successful_update"):
            if f[k] is not None:require(ts(f[k])<=o["assessment_at"] and (end is None or f[k]>=end),"freshness chronology")
        require(f["status"] is None or name(f["status"]),"supplied freshness label")
    if g=="SUFFICIENT":
        require(not any(f["operation"]==o["operation"] and f["horizon"]==o["horizon"] and f["status"] in ("STALE","UNACCEPTABLE","INSUFFICIENT") for f in a),"contradictory supplied freshness")
    v["freshness"]=sorted(a,key=lambda f:(f["horizon"],f["operation"]))
    v["limitations"]=ids(v["limitations"])
    require("SYNTHETIC_ONLY" in v["limitations"],"fixture limitation")

@dataclass(frozen=True)
class Snapshot:
    payload:bytes
    @property
    def digest(self):return sha256_bytes(self.payload)
    def data(self):return json.loads(self.payload)

def build(source,previous=None):
    x=deepcopy(source);exact_json(x)
    fields(x,("schema","snapshot_id","synthetic",*LABELS),"snapshot shape")
    require(x["schema"]==SCHEMA and x["synthetic"] is True and name(x["snapshot_id"]),"synthetic only")
    o=x["O1"];known=context(o)
    normalize_claims(x,o,known);setup(x["O5"],o,known);limits(x["O6"],o,known)
    if previous is None:require(o["previous_snapshot_id"] is None,"prior snapshot required")
    else:
        p=previous.data();old=p["O1"]
        require(o["previous_snapshot_id"]==p["snapshot_id"] and x["snapshot_id"]!=p["snapshot_id"],"immutable snapshot identity")
        require(all(o[k]==old[k] for k in ("analysis_id","identity","horizon","operation")) and o["assessment_at"]>=old["assessment_at"] and o["published_at"]>=old["published_at"] and o["data_as_of"]>=old["data_as_of"],"revision scope or chronology")
        before=p["O5"]["value"];after=x["O5"]["value"]
        if before is not None and x["O6"]["global_sufficiency"]["value"]=="SUSPENDED":
            active={s["setup_id"] for s in before["items"] if s["lifecycle"] in ("Watch","Developing","Confirmed","Extended")}
            require(not active or (after is not None and active<={s["setup_id"] for s in after["items"] if s["current_assessment"]=="SUSPENDED"}),"suspension lost last-known setup")
        if before is not None and after is not None:
            a={s["setup_id"]:s for s in after["items"]}
            for s in before["items"]:
                if s["setup_id"] not in a:continue
                n=a[s["setup_id"]]
                require(all(n[k]==s[k] for k in ("family","direction","horizon")),"immutable setup identity")
                if n["current_assessment"]=="SUSPENDED":
                    require(n["lifecycle"]==s["lifecycle"] and n["last_assessed_at"]==s["last_assessed_at"] and n["evidence_ids"]==s["evidence_ids"],"suspension changed last-known state")
                    require(not any(e["setup_id"]==s["setup_id"] for e in after["transition_log"][len(before["transition_log"]):]),"suspension supplied new transition")
            require(after["transition_log"][:len(before["transition_log"])]==before["transition_log"],"event history rewritten")
    return Snapshot(canonical_json_bytes(x))

def representations(snap):
    x=snap.data()
    # No market interpretation: explicit labels and lossless readable projection of each block.
    lines=["ARTIFICIAL — NOT FOR PRODUCTION",f"Snapshot: {x['snapshot_id']}",f"SHA-256: {snap.digest}"]
    for k,label in LABELS.items():
        lines.append(f"{k} — {label}")
        lines.append(json.dumps(x[k],ensure_ascii=False,sort_keys=True,indent=2))
    return {"snapshot_id":x["snapshot_id"],"content_digest":snap.digest,"synthetic":True,"structured":x,"human":"\n".join(lines)+"\n"}

def check_representations(snap,message):
    require(message==representations(snap),"representation differs from snapshot")
    return True
