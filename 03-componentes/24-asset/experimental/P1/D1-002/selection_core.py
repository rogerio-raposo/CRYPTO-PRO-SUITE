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
