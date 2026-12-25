"""Offline stage adapters for DF01. No acquisition, phase execution or lock.
DF-01-CL03 aggregation; these functions compute technical evidence only
and cannot authorize formal selection or lock.
"""
from dataclasses import dataclass
from decimal import Decimal as D
from itertools import product
from d1_runner import _detect,_sha256
from d1_swings import assert_swing_invariants
from d1_metrics import type7_quantile
from iterative_matching import match_swings
from scored_metrics import validate_records,ratio,delay_metrics,Metric,Window
from scored_pair import pair_metric
from synthetic_gate import detectors
from p1_profiles import M1_WINDOWS,M3_WINDOWS,M3_MULTIPLIERS,M3_ESTIMATORS,Q_VALUES,B_VALUES,M_VALUES,canonical_profile_id
from robust_reference import ASSETS,DEV_SEGMENTS
from selection_core import Candidate,pareto,detector_neighbors,detector_plateau,DensityCandidate,density_representatives

CELLS=tuple(product(ASSETS,DEV_SEGMENTS))
GRID=tuple(product(Q_VALUES,B_VALUES,M_VALUES))
RULE_ID="DF-01-CL03"

def key(d):
    return tuple(d[k] for k in (("window",) if d["method"]=="M1" else ("percentage",) if d["method"]=="M2" else ("estimator","window","multiplier")))

def registry(tf,method):
    ds={key(d):d for d in detectors(tf) if d["method"]==method}
    if not ds:raise ValueError("invalid method/timeframe")
    return ds

def detector_cell(rows,w,detector):
    """No structural engine calls; detector-only replay, prefix causal."""
    parts=[];delays=[];n=boundary=0
    for iid,bars in validate_records(rows,w):
        sw=tuple(_detect(bars,detector).swings);assert_swing_invariants(sw)
        lo=next((j for j,x in enumerate(bars) if x["open_time_us"]>=w.start_us),len(bars))
        for s in sw:
            e,c=s.extremum_index,s.confirmation_index
            if not 0<=e<=c<len(bars) or s.extremum_open_us!=bars[e]["open_time_us"] or s.confirmation_end_us!=bars[c]["interval_end_us"]:raise ValueError("detector timestamp mismatch")
        scored=[s for s in sw if s.confirmation_index>=lo]
        delays.extend(s.confirmation_index-s.extremum_index for s in scored)
        boundary+=sum(s.extremum_index<lo for s in scored);n+=len(bars)-lo
        parts.append((iid,lo,sw))
    delay=delay_metrics(delays)
    return {"input_sha256":_sha256(list(rows)),"window":w,"detector":detector,"parts":tuple(parts),
            "counts":{"scored_bars":n,"confirmed_swings":len(delays),"boundary_swings":boundary},
            "metrics":{"SwingDensity":ratio(len(delays),n,1000,w.min_bars,"TWO_SIDED"),
                       "ConfirmationDelayMedian":delay["ConfirmationDelayMedian"],"ConfirmationDelayP90":delay["ConfirmationDelayP90"]}}

def detector_edge(rows,w,a,b):
    """BASE only, no PS/events/structural configuration."""
    h=_sha256(list(rows))
    if any(x["window"]!=w or x["input_sha256"]!=h for x in (a,b)):raise ValueError("cell identity mismatch")
    m=na=nb=0
    parts=validate_records(rows,w)
    if len(parts)!=len(a["parts"]) or len(parts)!=len(b["parts"]):raise ValueError("island mismatch")
    for (iid,bars),(ia,lo,sa),(ib,lb,sb) in zip(parts,a["parts"],b["parts"]):
        if (iid,lo)!=(ia,lb) or ia!=ib:raise ValueError("island scope mismatch")
        match=match_swings([s for s in sa if s.extremum_index>=lo],[s for s in sb if s.extremum_index>=lo],bars,timeframe=w.timeframe)
        m+=match.match_count;na+=match.eligible_count_a;nb+=match.eligible_count_b
    stability=pair_metric(m,na,nb)
    da,db=(x["metrics"]["ConfirmationDelayMedian"] for x in (a,b))
    delta=abs(da.value-db.value) if da.support==db.support=="VALID" else None
    return {"disagreement":None if stability.support!="VALID" else D(1)-stability.value,
            "delay_change":delta,"stability":stability,"counts":(m,na,nb)}

def aggregate_metric(cells):
    """Approved policy: median valid cells; minimum 8/3."""
    if not set(cells)<=set(CELLS):raise ValueError("out-of-scope cell")
    valid={k:v for k,v in cells.items() if v is not None}
    if any(not v.is_finite() for v in valid.values()):raise ValueError("invalid metric")
    n=len(valid);a=len({k[0] for k in valid})
    return {"value":type7_quantile(list(valid.values()),D(".5")) if n>=8 and a>=3 else None,
            "n":n,"assets":a,"missing":tuple(k for k in CELLS if k not in valid)}

def edge_population(tf,method,observations):
    """Full frozen coordinate grid, no adjacency across estimators or gaps.
    Evaluate all coordinate-neighbor edges, preserve support and missingness.
    No selective removal from reference based on adequacy result."""
    ds=registry(tf,method)
    if method=="M2":
        if observations:raise ValueError("M2 baseline has no plateau")
        return {"status":"BASELINE_ONLY","edges":{}}
    axes=[M1_WINDOWS[tf]] if method=="M1" else [M3_ESTIMATORS,M3_WINDOWS,M3_MULTIPLIERS]
    coords=sorted(ds);expected={(a,b) for i,a in enumerate(coords) for b in coords[i+1:] if detector_neighbors(a,b,axes,estimator_axis=0 if method=="M3" else None)}
    if set(observations)-expected:raise ValueError("not a frozen neighbor")
    edges={}
    for e in sorted(expected):
        data=observations.get(e,{})
        if not set(data)<=set(CELLS):raise ValueError("out-of-scope edge cell")
        for v in data.values():
            if len(v)!=2 or any(x is not None and (not x.is_finite() or x<0) for x in v) or (v[0] is not None and v[0]>1):raise ValueError("invalid edge metric")
        edges[e]=tuple(aggregate_metric({c:v[j] for c,v in data.items()}) for j in range(2))
    return {"status":RULE_ID,"edges":edges,"coordinates":ds,"axes":axes}

def selection_plateau(tf,method,admissible,observations):
    ds=registry(tf,method)
    if not set(admissible)<=set(ds):raise ValueError("unknown detector")
    r=edge_population(tf,method,observations)
    if method=="M2":return r|{"eligible":tuple(sorted(admissible))}
    ids={c:"|".join(c) for c in ds}
    # A single aggregated observation/edge is supplied to the existing
    # fence primitive; its median is identical to the supported cell median.
    edges={(ids[a],ids[b]):[tuple(k["value"] for k in vals)] for (a,b),vals in r["edges"].items()}
    result=detector_plateau({v:k for k,v in ids.items()},r["axes"],[ids[k] for k in admissible],edges,estimator_axis=0 if method=="M3" else None)
    return r|{"plateau":result,"eligible":tuple(k for k,v in ids.items() if v in result["eligible"])}

@dataclass(frozen=True)
class StructuralEvidence:
    detector:tuple
    parameters:tuple
    status:str # ADMISSIBLE/REJECTED/INCONCLUSIVE; gate and coverage upstream
    objectives:tuple[D,...]

def structural_front(tf,method,retained,evidence,objective_names):
    """No weighted score. All 18 configs/detector required; no selection from
    a partial grid. Objective directions/aggregation per CL03; wrapper verifies availability.
    The output remains diagnostic (not a formal lock)."""
    if not objective_names or len(set(objective_names))!=len(objective_names):raise ValueError("objective registry")
    if any(n not in ("worst_deadline","verified_defects","adjacent_churn_change","adjacent_event_disagreement","adjacent_ps_disagreement") for n in objective_names):raise ValueError("unjustified objective")
    ds=registry(tf,method)
    if len(set(retained))!=len(retained) or len(retained)>3 or not set(retained)<=set(ds):raise ValueError("invalid retained detectors")
    expected=set(product(retained,GRID));seen={}
    for e in evidence:
        k=e.detector,e.parameters
        if k not in expected or k in seen or e.status not in ("ADMISSIBLE","REJECTED","INCONCLUSIVE"):raise ValueError("invalid evidence")
        if e.status=="ADMISSIBLE" and (len(e.objectives)!=len(objective_names) or any(not x.is_finite() or (name!="worst_deadline" and x<0) for name,x in zip(objective_names,e.objectives))):raise ValueError("invalid objective vector")
        seen[k]=e
    missing=expected-set(seen)
    if missing or any(e.status=="INCONCLUSIVE" for e in seen.values()):
        return {"status":"INCONCLUSIVE","reason":"INCOMPLETE_OR_UNRESOLVED_GRID","missing":tuple(sorted(missing)),"selected":()}
    front={}
    for d in retained:
        candidates=[]
        for params in GRID:
            e=seen[d,params]; cfg=dict(zip(("q","b","m"),params))
            cid=canonical_profile_id(method,tf,ds[d],cfg)
            candidates.append(Candidate(cid,e.objectives,e.status))
        front[d]=pareto(candidates)
    ids=tuple(sorted(x for f in front.values() for x in f))
    if len(ids)>3:return {"status":"INCONCLUSIVE","reason":"PARETO_CAPACITY_EXCEEDED","front":front,"selected":(),"alternatives":ids}
    return {"status":"DIAGNOSTIC_FRONT" if ids else "NO_ADMISSIBLE_PROFILE","front":front,"selected":ids}

def detector_fixture_summary(spec,tf,d):
    from synthetic_gate import generate,evaluate,match_targets
    from itertools import product
    missed=forbidden=extra=0;delays=[];cases=[]
    for fam,var in product(spec["families"],spec["variants"]):
        f=generate(spec,fam,var,tf); result=evaluate(f,d);cases.append((f.name,result["gate"]))
        if f.mode!="CLEAR":continue
        missed+=len(result["missed"]);forbidden+=len(result["forbidden"]);extra+=result["extra_scored"]
        s=_detect(f.candles,d).swings
        delays.extend(s[j].confirmation_index-f.targets[i][3] for i,j in match_targets(f,s))
    return {"gate":"PASS" if not missed and not forbidden else "FAIL","missed":missed,
            "forbidden":forbidden,"extra":extra,"worst_deadline":max(delays) if delays else None,"cases":tuple(cases)}

def detector_stage(tf,method,evidence,observations):
    """Evidence per full original grid. Each item holds synthetic gate summary,
    complete 16 named cell observations and integrity status.
    Result is technical only, never a lock; unresolved candidates block output."""
    ds=registry(tf,method)
    if set(evidence)!=set(ds):return {"status":"INCONCLUSIVE","reason":"INCOMPLETE_DETECTOR_GRID","selected":()}
    by_detector={};admissible=[];unresolved=[]
    for d in sorted(ds):
        x=evidence[d];g=x["synthetic"]
        if g["gate"] not in ("PASS","FAIL") or x["integrity"] not in ("PASS","FAIL","INCONCLUSIVE"):raise ValueError("invalid gate")
        if x["integrity"]=="FAIL" or g["gate"]=="FAIL":continue
        if x["integrity"]!="PASS" or set(x["cells"])!=set(CELLS):
            unresolved.append(d);continue
        def agg(name):
            return aggregate_metric({k:m[name].value if m[name].support=="VALID" else None for k,m in x["cells"].items()})
        density=agg("SwingDensity");delay=agg("ConfirmationDelayMedian")
        if density["value"] is None or delay["value"] is None or g["worst_deadline"] is None:
            unresolved.append(d);continue
        admissible.append(d);by_detector[d]={"density":density,"delay":delay}
    if unresolved:return {"status":"INCONCLUSIVE","reason":"UNRESOLVED_DETECTORS","unresolved":tuple(unresolved),"selected":()}
    plate=selection_plateau(tf,method,admissible,observations)
    if method!="M2" and (plate["plateau"]["status"]=="INCONCLUSIVE" or plate["plateau"].get("unresolved_edges")):
        return {"status":"INCONCLUSIVE","reason":"UNRESOLVED_ADJACENCY","plateau":plate,"selected":()}
    profile=[];objective=[]
    for d in plate["eligible"]:
        x=evidence[d];g=x["synthetic"];r=by_detector[d];cid="|".join(d)
        neighbors=[e[0]["value"] for k,e in plate["edges"].items() if d in k and e[0]["value"] is not None]
        adjacent=type7_quantile(neighbors,D(".5")) if neighbors else None
        adeq=(D(g["worst_deadline"]),D(g["forbidden"]+g["extra"]),r["delay"]["value"])+(() if adjacent is None else (adjacent,))
        objective.append(Candidate(cid,adeq,"ADMISSIBLE"))
        # Canonical complete evidence equivalence, excluding profile identity:
        # caller cannot assert equivalence with a single boolean.
        equivalence=(tuple((k,tuple(sorted(m.items()))) for k,m in sorted(x["cells"].items())),
                     tuple(sorted(g.items())),x["integrity"],
                     tuple(sorted((tuple(sorted(observations.get(k,{}).items())) for k in plate["edges"] if d in k),key=repr)))
        profile.append(DensityCandidate(cid,r["density"]["value"],D(g["worst_deadline"]),g["forbidden"]+g["extra"],adjacent,r["delay"]["value"],equivalence))
    nd=pareto(objective)
    reps=density_representatives([c for c in profile if c.id in nd])
    return {"status":"DIAGNOSTIC_REPRESENTATIVES" if reps["status"]=="REPRESENTATIVES_IDENTIFIED" else reps["status"],"rule":RULE_ID,
            "diagnostic":reps,"non_dominated":nd,"plateau":plate,"selected":reps["selected"] if reps["status"]=="REPRESENTATIVES_IDENTIFIED" else ()}

def structural_edge(rows,w,run_a,run_b):
    """One same-detector structural-neighbor cell. No density objective.
    Coverage is reported with support, not converted into a loss."""
    from scored_metrics import single
    from scored_pair import safe_pair
    if run_a["detector"]!=run_b["detector"]:raise ValueError("detector mismatch")
    def params(r):return tuple(D(r["structural"][k]) for k in ("q","b","m"))
    axes=[Q_VALUES,B_VALUES,M_VALUES]
    # Canonical decimal equality, including .25 vs 0.25 and 0 vs 0.00.
    aa,bb=params(run_a),params(run_b)
    if not detector_neighbors(aa,bb,[tuple(D(x) for x in axis) for axis in axes]):raise ValueError("not a structural neighbor")
    a,b=single(rows,run_a,w),single(rows,run_b,w)
    cmp=safe_pair(rows,run_a,run_b,w)
    def valid(m):return m.value if m.support=="VALID" else None
    churn_a,churn_b=(x["metrics"]["RegimeChurn"] for x in (a,b))
    ca,cb=valid(churn_a),valid(churn_b)
    churn=Observation(abs(ca-cb),"VALID") if ca is not None and cb is not None else Observation(None,"INCONCLUSIVE")
    def disagreement(k):
        if cmp["status"]!="COMPUTED":return Observation(None,"INCONCLUSIVE")
        m=cmp["result"]["metrics"][k]
        if m.support=="VALID":return Observation(D(1)-m.value,"VALID")
        # Only pair denominator zero is genuine non-applicability.
        if m.support=="NA" and m.denominator==0:return Observation(None,"NA")
        return Observation(None,"INCONCLUSIVE")
    event,ps=disagreement("EventStability"),disagreement("ProtectedSwingStability")
    return {"churn_change":churn.value,"event_disagreement":event.value,"ps_disagreement":ps.value,
            "observations":(churn,event,ps),
            "coverage":tuple(x["metrics"]["IndeterminateRate"] for x in (a,b)),
            "pair_status":cmp["status"],"hard_blocker":a["hard_blocker"] or b["hard_blocker"]}

# Each structural edge has 16 named cells. Explicit NA requires affirmative
# eligibility evidence, not a missing cell or an unavailable computation.
@dataclass(frozen=True)
class Observation:
    value:D|None
    support:str
    def __post_init__(self):
        if self.support not in ("VALID","INCONCLUSIVE","NA"):raise ValueError("bad support")
        if self.support=="VALID":
            if self.value is None or not self.value.is_finite() or self.value<0:raise ValueError("invalid observation")
        elif self.value is not None:raise ValueError("unsupported observation not a selection value")

STRUCTURAL_COMPONENTS=("adjacent_churn_change","adjacent_event_disagreement","adjacent_ps_disagreement")

def structural_neighbors():
    axes=[Q_VALUES,B_VALUES,M_VALUES]
    return tuple((a,b) for i,a in enumerate(GRID) for b in GRID[i+1:] if detector_neighbors(a,b,axes))

def aggregate_structural_edge(cells):
    if not set(cells)<=set(CELLS):raise ValueError("invalid cell")
    for row in cells.values():
        if len(row)!=3 or any(not isinstance(v,Observation) for v in row):raise ValueError("bad component")
        if any(v.value is not None and v.value>1 for v in row[1:]):raise ValueError("disagreement outside domain")
    out=[]
    for j in range(3):
        obs={c:r[j] for c,r in cells.items()}
        agg=aggregate_metric({c:v.value for c,v in obs.items() if v.support=="VALID"})
        na=tuple(c for c,v in obs.items() if v.support=="NA")
        status="VALID" if agg["value"] is not None else "NA" if j!=0 and len(na)==len(CELLS) else "INCONCLUSIVE"
        out.append(agg|{"status":status,"na_cells":na,"unavailable_cells":tuple(c for c in CELLS if c not in obs or obs[c].support=="INCONCLUSIVE")})
    return tuple(out)

@dataclass(frozen=True)
class StructuralAssessment:
    detector:tuple
    parameters:tuple
    status:str # mandatory gate and coverage adjudication; not a rank
    worst_deadline:D|None
    verified_defects:int|None

def structural_stage(tf,method,retained,assessments,edge_cells):
    """Approved CL03 structural composition. No real dataset or lock.
    All original edges incident to an admissible candidate are considered.
    Within a supported edge, cell-level NA may coexist with >=8 valid / >=3
    assets; mixed applicability across compared candidate/edge medians HOLD.
    Globally NA event/PS component can be explicitly excluded; churn cannot."""
    ds=registry(tf,method)
    if len(set(retained))!=len(retained) or len(retained)>3 or not set(retained)<=set(ds):raise ValueError("invalid retained detectors")
    expected=set(product(retained,GRID));by={}
    for a in assessments:
        k=(a.detector,a.parameters)
        if k not in expected or k in by or a.status not in ("ADMISSIBLE","REJECTED","INCONCLUSIVE"):raise ValueError("invalid assessment")
        if a.status=="ADMISSIBLE" and (a.worst_deadline is None or not a.worst_deadline.is_finite() or type(a.verified_defects)!=int or a.verified_defects<0):raise ValueError("invalid adequacy")
        by[k]=a
    if set(by)!=expected or any(a.status=="INCONCLUSIVE" for a in by.values()):
        return {"status":"INCONCLUSIVE","reason":"INCOMPLETE_OR_UNRESOLVED_ASSESSMENT","selected":()}
    adj=structural_neighbors();all_edges={(d,a,b) for d in retained for a,b in adj}
    if set(edge_cells)-all_edges:raise ValueError("not a structural edge")
    live={k for k,a in by.items() if a.status=="ADMISSIBLE"}
    active_edges=tuple(sorted((d,a,b) for d,a,b in all_edges if (d,a) in live or (d,b) in live))
    aggs={e:aggregate_structural_edge(edge_cells.get(e,{})) for e in active_edges}
    use=[];excluded=[];unresolved=[]
    for j,name in enumerate(STRUCTURAL_COMPONENTS):
        states=[a[j]["status"] for a in aggs.values()]
        if not states:continue
        if all(s=="VALID" for s in states):use.append(j)
        elif j!=0 and all(s=="NA" for s in states):excluded.append(name)
        else:unresolved.append(name)
    if unresolved:return {"status":"INCONCLUSIVE","reason":"INSUFFICIENT_OR_MIXED_APPLICABILITY","components":tuple(unresolved),"edge_support":aggs,"selected":()}
    ev=[]
    for k,a in sorted(by.items()):
        d,p=k
        if a.status!="ADMISSIBLE":
            ev.append(StructuralEvidence(d,p,a.status,()));continue
        values=(a.worst_deadline,D(a.verified_defects))
        for j in use:
            vs=[av[j]["value"] for (dd,x,y),av in aggs.items() if dd==d and p in (x,y)]
            if not vs:raise ValueError("missing incident edge")
            values+=(type7_quantile(vs,D(".5")),)
        ev.append(StructuralEvidence(d,p,a.status,values))
    names=("worst_deadline","verified_defects")+tuple(STRUCTURAL_COMPONENTS[j] for j in use)
    front=structural_front(tf,method,retained,ev,names)
    return front|{"rule":RULE_ID,"objectives":names,"excluded_na":tuple(excluded),"edge_support":aggs,"vectors":tuple(ev)}
