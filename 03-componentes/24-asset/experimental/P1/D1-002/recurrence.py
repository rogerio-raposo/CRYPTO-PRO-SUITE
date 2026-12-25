"""Prospective recurrence classification. Each call is one locked profile,
phase, timeframe. Pair evidence is reported but not attributed by assumption.
"""
from dataclasses import dataclass
from collections import defaultdict
from robust_reference import ASSETS

SEGMENTS={"VAL":("2025H1","2025H2"),"HOLDOUT":("2026JANMAY","2026JUNOCT")}
FAMILIES={
    "SwingDensity":"SWINGS",
    "ConfirmationDelayMedian":"SWINGS","ConfirmationDelayP90":"SWINGS",
    "RegimeChurn":"REGIME","IndeterminateRate":"REGIME","TransitionUtilization":"REGIME","ShortLivedRegimeRate":"REGIME",
    "ProtectedTurnover":"PROTECTED","MissingProtectedRate":"PROTECTED",
    "SwingStability_BASE":"SWINGS","FragmentationIndicator":"SWINGS","OmissionIndicator":"SWINGS",
    "ProtectedSwingStability":"PROTECTED","EventStability":"EVENTS","EventOrderConsistency":"EVENTS"
}
def family(metric):
    if metric.startswith("EventDensity/") and metric.split("/")[1] in ("BREACH","PCSB","CONTINUATION_BREAK","COUNTER_STRUCTURAL_BREAK","RECLAIM"):return "EVENTS"
    if metric not in FAMILIES:raise ValueError("unknown recurrence metric")
    return FAMILIES[metric]
PAIR={"SwingStability_BASE","FragmentationIndicator","OmissionIndicator","ProtectedSwingStability","EventStability","EventOrderConsistency"}
STATUSES={"ROBUST_EXCESS","MARGINAL_FLAG","WITHIN_REFERENCE","INCONCLUSIVE","NA"}
@dataclass(frozen=True)
class Evidence:
    asset:str
    segment:str
    metric:str
    status:str

def recurrence(rows,*,phase,timeframe):
    if phase not in SEGMENTS or timeframe not in ("4h","1d"):raise ValueError("not a validation scope")
    keys=set(); by_metric=defaultdict(set); by_cell=defaultdict(set)
    pair_flags=[];unresolved=[];marginal=[]
    for x in rows:
        k=(x.asset,x.segment,x.metric)
        if x.asset not in ASSETS or x.segment not in SEGMENTS[phase] or x.status not in STATUSES or k in keys:raise ValueError("duplicate or invalid cell")
        keys.add(k);fam=family(x.metric)
        if x.status=="INCONCLUSIVE":unresolved.append(k)
        if x.status=="MARGINAL_FLAG":marginal.append(k)
        if x.status!="ROBUST_EXCESS":continue
        if x.metric in PAIR:
            pair_flags.append(k);continue
        by_metric[x.metric].add(x.asset);by_cell[(x.asset,x.segment)].add(fam)
    repeated_metric={m:sorted(a) for m,a in by_metric.items() if len(a)>=2}
    repeated_cell={cell:sorted(f) for cell,f in by_cell.items() if len(f)>=2}
    return {"scope":{"phase":phase,"timeframe":timeframe},"family_registry":"PROVISIONAL_FOR_SYNTHETIC_TESTS","material_recurrence":bool(repeated_metric or repeated_cell),
            "repeated_metric":repeated_metric,"repeated_cell":[{"asset":a,"segment":s,"families":f} for (a,s),f in sorted(repeated_cell.items())],"unattributed_pair_flags":pair_flags,
            "unresolved":unresolved,"marginal":marginal,
            # No PASS conclusion: caller must check all mandatory metrics, synthetic gate and hard blockers.
            "status":"MATERIAL_RECURRING" if repeated_metric or repeated_cell else "INCONCLUSIVE" if unresolved or pair_flags else "NO_MATERIAL_RECURRENCE_OBSERVED"}
