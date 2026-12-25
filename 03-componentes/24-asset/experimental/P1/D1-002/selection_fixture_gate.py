"""Bounded offline integrated fixture gate for explicit frozen-registry detectors.
No prices other than the pinned synthetic specification. No DEV selection.
"""
from collections import Counter
from itertools import product
from decimal import Decimal as D
from selection_adapters import registry,GRID,StructuralAssessment,detector_fixture_summary
from synthetic_gate import generate
from synthetic_evidence import regime_clock
from structural_integration import case,run
from structural_units import check_case

def structural_fixture_gate(spec,tf,method,retained):
    ds=registry(tf,method)
    if len(set(retained))!=len(retained) or not set(retained)<=set(ds) or len(retained)>3:raise ValueError("invalid detector set")
    results=[];unit={}
    for cfg in GRID:
        q,b,m=cfg
        unit[cfg]=tuple(check_case(spec,tf,fid,q,b,int(m))["gate"] for fid in ("F1","F2","F3"))
    for det in retained:
        d=ds[det];dg=detector_fixture_summary(spec,tf,d)
        for cfg in GRID:
            q,b,m=cfg;issues=[];rows=[]
            # Existing deadline, not independent evidence-relative clock.
            deadline_delays=[] if dg["worst_deadline"] is None else [dg["worst_deadline"]]
            for fam,var in product(spec["families"],spec["variants"]):
                item=case(spec,tf,d,fam,var,q,b,int(m));issues.extend(item["issues"])
                f=generate(spec,fam,var,tf)
                if f.mode=="CLEAR":
                    r=run(f.candles,d,q,b,int(m))
                    for stage in regime_clock(f,fam,int(m),r["islands"][0]["regime_by_bar"]):
                        if stage["first_label"] is not None:deadline_delays.append(stage["first_label"]-stage["stage_end"])
                    # Missing first label is already captured by case deadline predicates.
                rows.append({"fixture":f.name,"issues":item["issues"],"run_sha256":item["run_sha256"]})
            if dg["gate"]!="PASS":issues.append("DETECTOR_GATE")
            if any(u!="PASS" for u in unit[cfg]):issues.append("UNIT_GATE")
            if not deadline_delays:issues.append("NO_DEADLINE_EVIDENCE")
            results.append({"detector":det,"parameters":cfg,"gate":"FAIL" if issues else "PASS",
                            "worst_deadline":max(deadline_delays) if deadline_delays else None,
                            "issues":dict(sorted(Counter(issues).items())),"fixtures":rows,"unit_gates":unit[cfg]})
    return results
