"""Prospective reference primitives (no workflow/data loader).
Support classification is supplied explicitly by the future scored-metric adapter.
"""
from dataclasses import dataclass
from decimal import Decimal
from d1_metrics import robust_fence

ASSETS=("BTCUSDT","ETHUSDT","SOLUSDT","XRPUSDT")
DEV_SEGMENTS=("2021H1","2022JUNNOV","2023H1","2023H2")

@dataclass(frozen=True)
class Cell:
    asset: str
    segment: str
    value: Decimal | None
    support: str  # VALID, NA, INCONCLUSIVE

def reference(cells, *, direction, bounded_rate=False):
    if direction not in ("UPPER","LOWER","TWO_SIDED"):
        raise ValueError("unknown direction")
    keys=[(c.asset,c.segment) for c in cells]
    if len(keys)!=len(set(keys)) or any(a not in ASSETS or s not in DEV_SEGMENTS for a,s in keys):
        raise ValueError("duplicate or out-of-scope DEV cell")
    for c in cells:
        if c.support not in ("VALID","NA","INCONCLUSIVE") or (c.support=="VALID" and (c.value is None or not c.value.is_finite() or c.value<0 or (bounded_rate and c.value>1))):
            raise ValueError("bad support/value")
    valid=[c for c in cells if c.support=="VALID"]
    def fold(items, min_n, min_a):
        a=len({c.asset for c in items})
        if len(items)<min_n or a<min_a:
            return {"status":"INSUFFICIENT_REFERENCE","n":len(items),"assets":a}
        return robust_fence([c.value for c in items],direction=direction,bounded_rate=bounded_rate)|{"assets":a}
    full=fold(valid,8,3)
    folds={a:fold([c for c in valid if c.asset!=a],4,2) for a in ASSETS}
    if full["status"]!="VALID" or any(f["status"]!="VALID" for f in folds.values()):
        return {"status":"LIMITED_REFERENCE","full":full,"folds":folds,"outer":None}
    all_f=[full,*folds.values()]
    return {"status":"VALID","full":full,"folds":folds,"outer":{
        "lower":None if full["lower"] is None else min(f["lower"] for f in all_f),
        "upper":None if full["upper"] is None else max(f["upper"] for f in all_f)}}

def excess(value, resolution, ref, *, support):
    if support=="NA": return "NA"
    if support!="VALID" or ref["status"]!="VALID": return "INCONCLUSIVE"
    if value is None or resolution is None or not value.is_finite() or not resolution.is_finite() or resolution<=0:
        raise ValueError("invalid observed value/resolution")
    full,outer=ref["full"],ref["outer"]
    for side,sign in (("lower",-1),("upper",1)):
        if full[side] is not None and sign*(value-full[side])>0:
            return "ROBUST_EXCESS" if sign*(value-outer[side])>resolution else "MARGINAL_FLAG"
    return "WITHIN_REFERENCE"
