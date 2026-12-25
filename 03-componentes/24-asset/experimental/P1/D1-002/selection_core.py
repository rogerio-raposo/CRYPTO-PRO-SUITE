"""Non-compensatory selection primitives. Does not read data or lock candidates.
All coordinates and objective directions must be explicitly declared upstream.
"""
from dataclasses import dataclass
from decimal import Decimal as D

@dataclass(frozen=True)
class Candidate:
    id:str
    adequacy:tuple[D,...]
    status:str  # ADMISSIBLE / REJECTED / INCONCLUSIVE

def pareto(candidates):
    ids=[c.id for c in candidates]
    if len(ids)!=len(set(ids)):raise ValueError("duplicate candidate")
    good=[]
    for c in candidates:
        if c.status not in ("ADMISSIBLE","REJECTED","INCONCLUSIVE"):raise ValueError("unknown status")
        if c.status=="ADMISSIBLE":
            if not c.adequacy or any(not x.is_finite() for x in c.adequacy):raise ValueError("incomplete comparable vector")
            good.append(c)
    if len({len(c.adequacy) for c in good})>1:raise ValueError("incomparable vectors")
    def dominates(a,b):
        return all(x<=y for x,y in zip(a.adequacy,b.adequacy)) and any(x<y for x,y in zip(a.adequacy,b.adequacy))
    return tuple(sorted(c.id for c in good if not any(dominates(a,c) for a in good if a.id!=c.id)))

def components(vertices,edges):
    vertices=set(vertices);graph={v:set() for v in vertices}
    for a,b in edges:
        if a==b or a not in vertices or b not in vertices:raise ValueError("invalid edge")
        graph[a].add(b);graph[b].add(a)
    remaining=set(vertices);groups=[]
    while remaining:
        stack=[min(remaining)];group=set()
        while stack:
            x=stack.pop()
            if x in group:continue
            group.add(x);stack.extend(graph[x]-group)
        remaining-=group;groups.append(tuple(sorted(group)))
    return tuple(sorted(groups))

def detector_neighbors(a,b,orders,*,estimator_axis=None):
    """Same family/timeframe enforced by caller. Adjacent in original full grid,
    never join omitted steps or cross categorical estimator axis."""
    if len(a)!=len(b) or len(a)!=len(orders):raise ValueError("bad coordinates")
    changes=0
    for j,(x,y,order) in enumerate(zip(a,b,orders)):
        if x not in order or y not in order:raise ValueError("out of grid")
        if x==y:continue
        if j==estimator_axis or abs(order.index(x)-order.index(y))!=1:return False
        changes+=1
    return changes==1

def detector_plateau(coordinates,orders,admissible,edge_cells,*,estimator_axis=None):
    """One family/TF, full original grid, fabricated DEV vectors in unit tests.
    edge_cells maps canonical adjacent id pair to (disagreement, abs delay change)
    rows, with None for unavailable components. No missing edge is stable.
    """
    from d1_metrics import type7_quantile,robust_fence
    ids=sorted(coordinates)
    if len(set(coordinates.values()))!=len(ids) or not set(admissible)<=set(ids):raise ValueError("invalid grid")
    adjacent={(a,b) for i,a in enumerate(ids) for b in ids[i+1:]
              if detector_neighbors(coordinates[a],coordinates[b],orders,estimator_axis=estimator_axis)}
    if set(edge_cells)-adjacent:raise ValueError("nonadjacent edge data")
    medians={}
    for e,rows in edge_cells.items():
        if any(len(r)!=2 or any(v is not None and (not v.is_finite() or v<0) for v in r) for r in rows):raise ValueError("invalid edge observation")
        if any(r[0] is not None and r[0]>1 for r in rows):raise ValueError("invalid disagreement")
        # Component-specific support upstream; no substitution with zero.
        medians[e]=tuple(type7_quantile([r[k] for r in rows if r[k] is not None],D(".5")) for k in range(2))
    refs=tuple(robust_fence([r[k] for r in medians.values() if r[k] is not None],direction="UPPER",bounded_rate=(k==0)) for k in range(2))
    if any(r["status"]!="VALID" for r in refs):
        return {"status":"INCONCLUSIVE","eligible":(),"groups":(),"medians":medians,"references":refs}
    stable=[e for e,v in medians.items() if set(e)<=set(admissible) and all(x is not None and x<=r["upper"] for x,r in zip(v,refs))]
    groups=tuple(g for g in components(admissible,stable) if len(g)>=3)
    return {"status":"PLATEAU_OBSERVED" if groups else "NO_PLATEAU_OBSERVED",
            "eligible":tuple(sorted(x for g in groups for x in g)),"groups":groups,"medians":medians,"references":refs,
            "unresolved_edges":tuple(sorted(e for e in adjacent if e not in medians or any(v is None for v in medians[e])))}

@dataclass(frozen=True)
class DensityCandidate:
    id:str
    density:D
    worst_deadline:D
    forbidden_excess:int
    adjacent_disagreement:D|None
    dev_delay:D
    equivalence:tuple  # complete required metrics supplied by caller

def density_representatives(candidates):
    """No ranking by density quality. Even central stratum ambiguity is HOLD.
    Missing adjacent comparison is never replaced with a numeric value.
    """
    if len({c.id for c in candidates})!=len(candidates):raise ValueError("duplicate candidate")
    bins={}
    for c in candidates:
        if not all(v.is_finite() for v in (c.density,c.worst_deadline,c.dev_delay)) or c.density<0 or c.dev_delay<0 or c.forbidden_excess<0:raise ValueError("invalid metric")
        bins.setdefault(c.density,[]).append(c)
    densities=sorted(bins)
    if len(densities)>3 and len(densities)%2==0:return {"status":"INCONCLUSIVE","reason":"AMBIGUOUS_MEDIAN_STRATUM","selected":()}
    selected=[];unresolved=[]
    for density in (densities if len(densities)<=3 else [densities[0],densities[len(densities)//2],densities[-1]]):
        pool=bins[density]
        for key in ("worst_deadline","forbidden_excess","adjacent_disagreement","dev_delay"):
            if len(pool)==1:break
            vals=[getattr(c,key) for c in pool]
            if any(v is None for v in vals):
                if all(v is None for v in vals):continue
                break
            best=min(vals);pool=[c for c in pool if getattr(c,key)==best]
        if len(pool)>1 and (not pool[0].equivalence or any(c.equivalence!=pool[0].equivalence or c.adjacent_disagreement!=pool[0].adjacent_disagreement or c.dev_delay!=pool[0].dev_delay for c in pool[1:])):
            unresolved.append(tuple(sorted(c.id for c in pool)))
        else:selected.append(min(c.id for c in pool))
    return {"status":"INCONCLUSIVE" if unresolved else "REPRESENTATIVES_IDENTIFIED" if selected else "NO_ELIGIBLE_CANDIDATES",
            "selected":tuple(selected),"unresolved":tuple(unresolved)}
