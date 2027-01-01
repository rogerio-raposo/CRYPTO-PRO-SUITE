"""CP154 artificial conditional semantic consistency; not a synthesis evaluator."""
from copy import deepcopy
from replay import canonical_json_bytes,sha256_bytes

SCHEMA="ASSET-SYNTHESIS-CANDIDATE-1"
STATES={"SATISFIED","NOT SATISFIED","INDETERMINATE"}
ROLES={"Premise-Defining","Gate Evidence","Supporting","Opposing","Contextual"}
GATES={
"F1":("Trend Integrity Preserved","Valid Continuation Location","Directional Resumption"),
"F2":("Valid Structure","PCSB","Acceptance Outside Structure"),
"F3":("Prior Structure Lost","Transition Resolved","Opposite Structure Established"),
"F4":("Range Remains Valid","Relevant Extreme Interaction","Rejection or Re-Acceptance Inside Range")}
D3_GATES={("F2","Acceptance Outside Structure"),("F4","Rejection or Re-Acceptance Inside Range")}
LABELS={"BIAS":{"Bullish","Bearish","Balanced","Indeterminate"},"COHERENCE":{"High","Moderate","Low","Indeterminate"}}
class InputError(ValueError):pass
def require(ok,msg):
    if not ok:raise InputError(msg)
def name(x):return type(x) is str and bool(x) and x.strip()==x
def ts(x):
    require(type(x) is int and x>=0,"timestamp");return x
def ids(x):
    require(type(x) is list and all(name(y) for y in x) and len(x)==len(set(x)),"identifiers")
    return sorted(x)
def unique(items,key):
    require(type(items) is list,"collection")
    out={}
    for x in items:
        k=x[key];require(name(k) and k not in out,"duplicate identifier");out[k]=x
    return dict(sorted(out.items()))
def exact(x):
    require(x is None or type(x) in (str,bool,int,list,dict),"noncanonical scalar")
    if type(x) is list:
        for a in x:exact(a)
    if type(x) is dict:
        require(all(name(k) for k in x),"field name")
        for a in x.values():exact(a)
def digest(x):return sha256_bytes(canonical_json_bytes(x))
def bounds(x,t):
    a=ts(x["valid_from"]);b=x["valid_until"]
    if b is not None:require(ts(b)>a,"validity interval")
    return a<=t and (b is None or t<b)
def freeze(snapshots,cutoff):
    """Fixture adapter selects an already assembled prior snapshot, not a historical inference engine."""
    ts(cutoff)
    eligible=[s for s in snapshots if ts(s["assessment_at"])<=cutoff and ts(s["as_of"])<=cutoff]
    if not eligible:return None
    at=max(s["assessment_at"] for s in eligible)
    found=[s for s in eligible if s["assessment_at"]==at]
    require(len(found)==1,"ambiguous supplied snapshot")
    return deepcopy(found[0])

def evidence_registry(x):
    i=x["identity"];t=x["assessment_at"];cut=x["as_of"]
    keys={"asset","instrument","venue","market","price_unit","volume_unit","timeframe","horizon","source","source_regime","dataset","data_version","island","operation"}
    require(type(i) is dict and set(i)==keys and all(name(v) for v in i.values()),"identity")
    ev=unique(x["evidence"],"evidence_id")
    for e in ev.values():
        require(e["identity"]==i and e["synthetic"] is True and type(e["revision"]) is int and e["revision"]>0,"evidence identity/revision")
        require(e["dimension"] in ("D1","D2","D3","D4","D5","CSM_CONTEXT") and e["class"] in ("Observed","Derived","Proxy","Model-Estimated"),"dimension/class")
        require(all(name(e[k]) for k in ("meaning","source_ref","provenance","method")),"evidence provenance")
        require(ts(e["observation_end"])<=cut and e["observation_end"]<=ts(e["detected_at"])<=t,"future evidence")
        require(all(type(e[k]) is bool for k in ("complete","admissible","verified")),"evidence flags")
        require(e["availability"] in ("AVAILABLE","NOT_EVALUATED","UNAVAILABLE","NOT_APPLICABLE") and e["sufficiency"] in (None,"SUFFICIENT","DEGRADED","INSUFFICIENT","SUSPENDED"),"evidence status")
        bounds(e,t);e["parents"]=ids(e["parents"])
        require(set(e["parents"])<=set(ev),"unknown parent")
    visiting=set();done=set()
    def visit(k):
        require(k not in visiting,"cyclic lineage")
        if k in done:return
        visiting.add(k)
        for p in ev[k]["parents"]:
            require(ev[p]["observation_end"]<=ev[k]["observation_end"] and ev[p]["detected_at"]<=ev[k]["detected_at"],"noncausal parent")
            visit(p)
        visiting.remove(k);done.add(k)
    for k in ev:visit(k)
    return ev

def eligible(e,t):
    return e["complete"] and e["admissible"] and e["verified"] and e["availability"]=="AVAILABLE" and e["sufficiency"] in ("SUFFICIENT","DEGRADED") and bounds(e,t)

def evaluate(source):
    x=deepcopy(source);exact(x)
    require(x["schema"]==SCHEMA and x["synthetic"] is True and name(x["snapshot_id"]) and name(x["profile"]),"fixture only")
    t=ts(x["assessment_at"]);require(ts(x["as_of"])<=t,"snapshot clock")
    ev=evidence_registry(x)
    def usable(k):
        return eligible(ev[k],t) and all(usable(p) for p in ev[k]["parents"])
    scenarios=unique(x["scenarios"],"scenario_id")
    require(x["scenario_availability"] in ("AVAILABLE","NOT_EVALUATED","UNAVAILABLE") and (x["scenario_availability"]=="AVAILABLE" or not scenarios),"scenario availability")
    owners={};allclaims={}
    for sid,s in scenarios.items():
        require(s["identity"]==x["identity"] and s["kind"] in ("INTRINSIC","SCENARIO"),"scenario scope")
        require((s["kind"]=="INTRINSIC" and s["direction"] is None and s["family"] is None) or
                (s["kind"]=="SCENARIO" and s["direction"] in ("UP","DOWN","TWO_SIDED") and s["family"] in (None,*GATES)),"scenario direction/family")
        s["competitors"]=ids(s["competitors"]);require(set(s["competitors"])<=set(scenarios)-{sid},"competitor references")
        preds=unique(s["predicates"],"predicate_id")
        gates=unique(s["gates"],"gate_id")
        claims=unique(s["claims"],"claim_id")
        require(not gates if s["family"] is None else set(gates)<=set(GATES[s["family"]]),"unexpected hard gate")
        # Scope-local targets, distinct IDs across predicates/gates/claims.
        require(len(set(preds)|set(gates)|set(claims))==len(preds)+len(gates)+len(claims),"ambiguous target")
        for cid,c in claims.items():
            require(cid not in allclaims,"ambiguous shared claim definition")
            allclaims[cid]=c;owners[cid]=sid
        s["predicates"]=list(preds.values());s["gates"]=list(gates.values());s["claims"]=list(claims.values())
    result=[]
    for sid,s in scenarios.items():
        preds={v["predicate_id"]:v for v in s["predicates"]};gates={v["gate_id"]:v for v in s["gates"]};claims={v["claim_id"]:v for v in s["claims"]}
        expected=set(GATES[s["family"]]) if s["family"] else set()
        s["claim_refs"]=ids(s["claim_refs"]);require(set(s["claim_refs"])<=set(allclaims)-set(claims),"claim reference")
        require(all(scenarios[owners[c]]["kind"]=="INTRINSIC" for c in s["claim_refs"]),"cross-scenario claim reference")
        if s["required_predicates"] is not None:
            s["required_predicates"]=ids(s["required_predicates"])
        required=set(s["required_predicates"] or [])
        targets=set(preds)|set(gates)|expected|set(claims)|required
        bindings=set()
        for b in s["bindings"]:
            fields=(b["evidence_id"],b["role"],b["target"])
            eid,role,target=fields
            require(eid in ev and role in ROLES and (target is None or target in targets),"role binding")
            require(role not in ("Gate Evidence","Premise-Defining") or target is not None,"decisive target")
            require(role!="Gate Evidence" or target in expected,"gate role target")
            require(role!="Premise-Defining" or target in set(preds)|required,"premise target")
            require(ev[eid]["dimension"]!="CSM_CONTEXT" or role=="Contextual","CSM role")
            require(fields not in bindings,"duplicate role binding");bindings.add(fields)
        s["bindings"]=sorted(s["bindings"],key=lambda b:(b["evidence_id"],b["role"],b["target"] or ""))
        conflicts=unique(s["conflicts"],"conflict_id")
        for f in conflicts.values():
            require(f["type"] in ("CFT-1","CFT-2","CFT-3","CFT-4") and f["disposition"] in ("RESOLVED","UNRESOLVED") and type(f["decisive"]) is bool and name(f["reason"]),"conflict declaration")
            require(ts(f["detected_at"])<=t,"future conflict")
            f["evidence_ids"]=ids(f["evidence_ids"]);f["targets"]=ids(f["targets"]);f["resolution_evidence"]=ids(f["resolution_evidence"])
            require(bool(f["evidence_ids"]) and set(f["evidence_ids"])<={b[0] for b in bindings} and bool(f["targets"]) and set(f["targets"])<=targets,"conflict references")
            require(set(f["resolution_evidence"])<={b[0] for b in bindings},"resolution scope")
            if f["disposition"]=="RESOLVED":require(bool(f["resolution_evidence"]) and all(usable(e) for e in f["resolution_evidence"]),"resolution evidence")
            else:require(not f["resolution_evidence"],"unresolved resolution")
        s["conflicts"]=list(conflicts.values())
        def blocking(target):
            return [f for f in conflicts.values() if target in f["targets"] and f["disposition"]=="UNRESOLVED" and f["decisive"] and f["type"] in ("CFT-2","CFT-3","CFT-4")]
        def basis(row,target,role):
            state=row["state"];require(state in STATES and type(row["verified"]) is bool and type(row["independent_negative"]) is bool,"supplied predicate")
            require(ts(row["as_of"])<=x["as_of"],"future predicate")
            row["evidence_ids"]=ids(row["evidence_ids"]); eids=row["evidence_ids"]
            require(set(eids)<=set(ev),"unknown basis")
            reasons=[]
            if not eids or not all((k,role,target) in bindings and usable(k) and ev[k]["observation_end"]<=row["as_of"] for k in eids):
                reasons.append("BASIS_UNAVAILABLE")
            if not row["verified"] or not bounds(row,t):reasons.append("UNVERIFIED_OR_EXPIRED")
            if role=="Gate Evidence" and (s["family"],target) in D3_GATES and not any(ev[k]["dimension"]=="D3" for k in eids):reasons.append("D3_BASIS_REQUIRED")
            fs=blocking(target)
            independent=state=="NOT SATISFIED" and row["independent_negative"] and any(k not in {e for f in fs for e in f["evidence_ids"]} for k in eids)
            if fs and not independent:reasons.extend("CONFLICT:"+f["conflict_id"] for f in fs)
            effective=state if not reasons else "INDETERMINATE"
            return {"id":target,"declared_state":state,"effective_state":effective,"evidence_ids":eids,"reasons":sorted(reasons)}
        pchecks={}
        for k in sorted(set(preds)|required):
            pchecks[k]=basis(preds[k],k,"Premise-Defining") if k in preds else {"id":k,"declared_state":None,"effective_state":"INDETERMINATE","evidence_ids":[],"reasons":["MISSING_REQUIRED_PREDICATE"]}
        gchecks={}
        for k in sorted(expected):
            if k not in gates:
                gchecks[k]={"id":k,"declared_state":None,"effective_state":"INDETERMINATE","evidence_ids":[],"reasons":["MISSING_REQUIRED_GATE"]}
            else:
                row=gates[k];require(row["gate_type"] in ("State","Event","Persistence"),"gate type")
                row["required_predicates"]=ids(row["required_predicates"])
                require(set(row["required_predicates"])<=set(pchecks),"gate predicate reference")
                q=basis(row,k,"Gate Evidence")
                for p in row["required_predicates"]:
                    if pchecks[p]["effective_state"]!="SATISFIED":
                        q["reasons"].append("REQUIRED_PREDICATE:"+p)
                if q["reasons"]:q["effective_state"]="INDETERMINATE"
                q["reasons"].sort();gchecks[k]=q
        states=[g["effective_state"] for g in gchecks.values()]
        diag="NOT_EVALUATED" if not expected else "HAS_NOT_SATISFIED" if "NOT SATISFIED" in states else "HAS_INDETERMINATE" if "INDETERMINATE" in states else "ALL_SUPPLIED_REQUIRED_GATES_SATISFIED"
        cchecks=[]
        for k,c in claims.items():
            require(c["kind"] in ("BIAS","COHERENCE","INTRINSIC") and (c["kind"]!="BIAS" or s["kind"]=="INTRINSIC"),"claim kind/scope")
            v=c["value"];require(v is None or name(v),"claim value")
            if c["kind"] in LABELS:require(v is None or v in LABELS[c["kind"]],"claim label")
            require(c["confidence"] in (None,"C0","C1","C2","C3","C4"),"confidence label")
            deps=c["dependencies"];negative=[];unavailable=[];contradictions=[]
            if deps is None:unavailable.append("DEPENDENCIES_NOT_DECLARED")
            else:
                require(set(deps)=={"predicates","gates","evidence"},"dependency shape")
                for d in deps:deps[d]=ids(deps[d])
                require(set(deps["predicates"])<=set(pchecks) and set(deps["gates"])<=set(gchecks) and set(deps["evidence"])<=set(ev),"claim dependency")
                if not any(deps.values()):unavailable.append("EMPTY_DEPENDENCIES")
                if s["required_predicates"] is None:unavailable.append("REQUIRED_PREDICATES_NOT_DECLARED")
                for d,records in [("predicates",pchecks),("gates",gchecks)]:
                    for a in sorted(set(deps[d])|(required if d=="predicates" else set())):
                        q=records[a];st=q["effective_state"]
                        if st=="NOT SATISFIED":negative.append(a)
                        elif st=="INDETERMINATE":unavailable.append(a)
                        contradictions.extend(f["conflict_id"] for f in blocking(a) if f["type"]=="CFT-3")
                for a in deps["evidence"]:
                    if not usable(a) or ev[a]["dimension"]=="CSM_CONTEXT" or not any(b[0]==a and b[2]==k and b[1]!="Contextual" for b in bindings):unavailable.append(a)
            for f in blocking(k):
                (contradictions if f["type"]=="CFT-3" else unavailable).append(f["conflict_id"])
            if c["confidence"]=="C0":unavailable.append("C0")
            disp="NOT_EVALUATED" if v is None else "SUPPLIED_CLASSIFICATION_RETAINED" if v=="Indeterminate" else "WITHHELD_DECISIVE_CONTRADICTION" if contradictions else "WITHHELD_PREMISE_NOT_SATISFIED" if negative else "WITHHELD_DEPENDENCY_UNAVAILABLE" if unavailable else "SUPPLIED_CLASSIFICATION_RETAINED"
            cchecks.append({"claim_id":k,"kind":c["kind"],"supplied_value":v,"admitted_value":v if disp=="SUPPLIED_CLASSIFICATION_RETAINED" else None,
                "disposition":disp,"negative":sorted(set(negative)),"unavailable":sorted(set(unavailable)),"contradictions":sorted(set(contradictions)),"supplied_confidence":c["confidence"]})
        result.append({"scenario":s,"premise_checks":list(pchecks.values()),"gate_checks":list(gchecks.values()),"gate_diagnostic":diag,"claim_checks":cchecks})
    output={"schema":SCHEMA,"snapshot_id":x["snapshot_id"],"profile":x["profile"],"synthetic":True,"identity":x["identity"],"as_of":x["as_of"],"assessment_at":t,
        "evidence":list(ev.values()),"scenario_availability":x["scenario_availability"],"scenarios":result,"restriction":"CONDITIONAL_CHECK_ONLY_NOT_MARKET_CLASSIFICATION"}
    return output,digest(output)
