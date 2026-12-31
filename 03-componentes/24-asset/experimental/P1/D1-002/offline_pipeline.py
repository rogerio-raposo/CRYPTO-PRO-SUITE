"""D1-002 offline evidence composition and fixture replay.
Only synthetic fixture rows; never emits formal lock or reads any dataset.
"""
from itertools import product
from decimal import Decimal as D
from selection_adapters import (CELLS,GRID,registry,detector_cell,detector_edge,edge_population,
    detector_fixture_summary,detector_stage,structural_stage,StructuralAssessment,structural_neighbors,structural_edge)
from selection_fixture_gate import structural_fixture_gate
from phase_control_d1002 import EXPERIMENT,verify_fixture_rows,scope,digest
from scored_metrics import replay,single
from p1_profiles import canonical_profile_id
from robust_reference import Cell,reference,excess
from recurrence import Evidence,recurrence

GROUPS=tuple(product(("4h","1d"),("M1","M2","M3")))

def compose_group(tf,method,detector_evidence,detector_edges,structure_provider):
    """Orchestrate two approved selection stages; provider is invoked only
    for retained detector coordinates, never for an unresolved detector stage."""
    d=detector_stage(tf,method,detector_evidence,detector_edges)
    result={"scope":"OFFLINE_REHEARSAL","timeframe":tf,"method":method,"detector_stage":d}
    if d["status"]=="NO_ELIGIBLE_CANDIDATES":
        return result|{"status":"NO_ADMISSIBLE_PROFILE","candidates":()}
    if d["status"]!="DIAGNOSTIC_REPRESENTATIVES":
        return result|{"status":"INCONCLUSIVE","reason":"DETECTOR_STAGE","candidates":()}
    ds=registry(tf,method);keys={ "|".join(k):k for k in ds}
    retained=tuple(keys[c] for c in d["selected"])
    assessments,edges=structure_provider(retained)
    s=structural_stage(tf,method,retained,assessments,edges)
    result["structural_stage"]=s
    if s["status"]=="DIAGNOSTIC_FRONT":
        return result|{"status":"DIAGNOSTIC_PROPOSAL","candidates":s["selected"]}
    if s["status"]=="NO_ADMISSIBLE_PROFILE":
        return result|{"status":"NO_ADMISSIBLE_PROFILE","candidates":()}
    return result|{"status":"INCONCLUSIVE","reason":"STRUCTURAL_STAGE","candidates":()}

def compose_all(groups):
    if set(groups)!=set(GROUPS):return {"scope":"OFFLINE_REHEARSAL","status":"INCONCLUSIVE","reason":"INCOMPLETE_METHOD_TIMEFRAME_GRID","candidates":()}
    from phase_control_d1002 import profile_registry
    reg=profile_registry();out=[]
    for (tf,method),r in sorted(groups.items()):
        if r.get("scope")!="OFFLINE_REHEARSAL" or r["timeframe"]!=tf or r["method"]!=method or r["status"] not in ("DIAGNOSTIC_PROPOSAL","NO_ADMISSIBLE_PROFILE","INCONCLUSIVE"):raise ValueError("bad group")
        ids=r["candidates"]
        if len(ids)>3 or len(set(ids))!=len(ids) or any(reg.get(i)!=(method,tf) for i in ids):raise ValueError("out-of-scope candidates")
        if (r["status"]=="DIAGNOSTIC_PROPOSAL")!=bool(ids):raise ValueError("status/candidates mismatch")
        out.extend(ids)
    blocked=tuple(k for k,v in sorted(groups.items()) if v["status"]=="INCONCLUSIVE")
    return {"scope":"OFFLINE_REHEARSAL","status":"INCONCLUSIVE" if blocked else "DIAGNOSTIC_PROPOSAL" if out else "NO_ADMISSIBLE_PROFILE",
            "blocked":blocked,"candidates":() if blocked else tuple(sorted(out))}

def fixture_cells(spec,tf,family="S1",variant=0):
    """Synthetic OHLC shifted into each frozen calendar cell; deliberately not
    full market exposure. Distinct cells may reuse identical shapes: no inference."""
    from synthetic_gate import generate
    f=generate(spec,next(x for x in spec["families"] if x["id"]==family),spec["variants"][variant],tf)
    out={}
    for a,s in CELLS:
        w=scope("DEV")[a,tf,s];offset=w.start_us-f.candles[f.warmup]["open_time_us"]
        rows=[dict(x,open_time_us=x["open_time_us"]+offset,interval_end_us=x["interval_end_us"]+offset) for x in f.candles if x["interval_end_us"]+offset<=w.end_us]
        out[a,s]={"rows":rows,"sha256":digest(rows)}
    return out

def measured_detector_evidence(spec,tf,method,cells):
    return _measure_detectors(spec,tf,method,cells,
        lambda c,source:verify_fixture_rows(source["rows"],"DEV",(c[0],tf,c[1]),expected_sha256=source["sha256"]))

def _measure_detectors(spec,tf,method,cells,validate_source):
    """Shared computation; caller supplies scope-specific admission before replay."""
    if set(cells)!=set(CELLS):raise ValueError("incomplete admitted cells")
    ds=registry(tf,method);ev={};compiled={}
    edges=edge_population(tf,method,{})["edges"]
    out_edges={e:{} for e in edges}
    for d,config in ds.items():
        measures={}
        for c,source in cells.items():
            w=validate_source(c,source)
            result=detector_cell(source["rows"],w,config)
            if "coverage" in source and result["counts"]["scored_bars"]!=source["coverage"]["score_kept"]:
                raise ValueError("detector scored exposure mismatch")
            measures[c]=result["metrics"];compiled[d,c]=result
        # The technical invariant audit validates detected swing timestamps;
        # comprehensive prefix tests remain separate from this rehearsal.
        ev[d]={"synthetic":detector_fixture_summary(spec,tf,config),"integrity":"PASS","cells":measures}
    for a,b in edges:
        for c,source in cells.items():
            result=detector_edge(source["rows"],scope("DEV")[c[0],tf,c[1]],compiled[a,c],compiled[b,c])
            out_edges[a,b][c]=(result["disagreement"],result["delay_change"])
    return ev,out_edges

def measured_structure(spec,tf,method,retained,cells):
    if set(cells)!=set(CELLS):raise ValueError("incomplete synthetic cells")
    ds=registry(tf,method);gates=structural_fixture_gate(spec,tf,method,retained)
    assessments=[];edges={};runs={}
    for g in gates:
        d,p=g["detector"],g["parameters"]
        config=dict(zip(("q","b","m"),p));pid=canonical_profile_id(method,tf,ds[d],config)
        hard=False;unresolved=False
        for c,source in cells.items():
            w=verify_fixture_rows(source["rows"],"DEV",(c[0],tf,c[1]),expected_sha256=source["sha256"])
            r=replay(source["rows"],w,profile_id=pid,detector=ds[d],structural=config);runs[d,p,c]=r
            metric=single(source["rows"],r,w);hard|=metric["hard_blocker"]
            # Explicit synthetic coverage diagnostic: a completely abstaining
            # scored series is unresolved, never a release criterion for markets.
            if metric["counts"]["scored_bars"]==0 or metric["regimes"]["INDETERMINATE"]==metric["counts"]["scored_bars"]:unresolved=True
        status="REJECTED" if hard or g["gate"]!="PASS" else "INCONCLUSIVE" if unresolved else "ADMISSIBLE"
        assessments.append(StructuralAssessment(d,p,status,None if g["worst_deadline"] is None else D(g["worst_deadline"]),0 if status=="ADMISSIBLE" else None))
    for d in retained:
        for a,b in structural_neighbors():
            edges[d,a,b]={}
            for c,source in cells.items():
                w=scope("DEV")[c[0],tf,c[1]]
                r=structural_edge(source["rows"],w,runs[d,a,c],runs[d,b,c])
                edges[d,a,b][c]=r["observations"]
    return assessments,edges

def dev_references(metric_cells):
    """DEV-only complete named cells for a fixed profile or canonical pair.
    Freeze every metric reference and its direction; later phases never refit."""
    if set(metric_cells)!=set(CELLS):raise ValueError("incomplete DEV reference scope")
    names=set(next(iter(metric_cells.values())))
    if not names or any(set(row)!=names for row in metric_cells.values()):raise ValueError("metric registry mismatch")
    out={}
    for name in sorted(names):
        obs=[(a,s,metric_cells[a,s][name]) for a,s in CELLS]
        direction=obs[0][2].direction;bounded=obs[0][2].bounded_rate
        if any(m.direction!=direction or m.bounded_rate!=bounded for _,_,m in obs):raise ValueError("metric definition changed")
        out[name]={"direction":direction,"bounded_rate":bounded,
                   "reference":reference([Cell(a,s,m.value,m.support) for a,s,m in obs],direction=direction,bounded_rate=bounded)}
    return out

def compare_validation(phase,tf,frozen,metric_cells):
    """One profile, no pair attribution. Returns recurrence evidence, not PASS."""
    from recurrence import SEGMENTS,PAIR
    from robust_reference import ASSETS
    if phase not in SEGMENTS or set(metric_cells)!=set(product(ASSETS,SEGMENTS[phase])):raise ValueError("validation scope")
    if any(set(row)!=set(frozen) for row in metric_cells.values()):raise ValueError("metric mismatch")
    flags=[]
    for (a,s),row in sorted(metric_cells.items()):
        for name,m in sorted(row.items()):
            ref=frozen[name]
            if m.direction!=ref["direction"] or m.bounded_rate!=ref["bounded_rate"]:raise ValueError("metric definition changed")
            flags.append(Evidence(a,s,name,excess(m.value,m.resolution,ref["reference"],support=m.support)))
    return {"scope":"OFFLINE_REHEARSAL","flags":tuple(flags),"recurrence":recurrence(flags,phase=phase,timeframe=tf)}
