"""Candidate monotonic PS matcher for prospective review; not wired to scoring.
DF01 explicitly requires PS alignment monotonic, legacy greedy can cross.
Candidate optimization: max cardinality, min total promotion bar distance,
earliest index sequence. Underlying BASE comparison unchanged.
"""
from decimal import Decimal as D
from dataclasses import dataclass
from d1_matching import ProtectedMatchedPair,ProtectedMatchingResult,_window
from iterative_matching import solve

@dataclass(frozen=True)
class Edge:
    a_index:int
    b_index:int
    a_extremum_index:int
    b_extremum_index:int
    bar_distance:int

def monotonic_protected(protected_a,protected_b,swing_matching,*,timeframe):
    max_bars,_=_window(timeframe,"BASE")
    def universe(ps,ext):
        ext=set(ext);p=[(j,x) for j,x in enumerate(ps) if x.action.startswith("PROMOTE:")]
        if any(x.bar_index>y.bar_index for (_,x),(_,y) in zip(p,p[1:])):raise ValueError("nonchronological promotions")
        return [(j,x) for j,x in p if x.extremum_index in ext],tuple(j for j,x in p if x.extremum_index not in ext)
    a,ia=universe(protected_a,swing_matching.eligible_extrema_a)
    b,ib=universe(protected_b,swing_matching.eligible_extrema_b)
    underlying={(p.a_extremum_index,p.b_extremum_index) for p in swing_matching.matched_pairs}
    def edge(i,j):
        ai,x=a[i];bi,y=b[j]
        d=abs(x.bar_index-y.bar_index)
        if (x.extremum_index,y.extremum_index) not in underlying or d>max_bars:return None
        return Edge(ai,bi,x.extremum_index,y.extremum_index,d)
    chosen=solve(len(a),len(b),edge,lambda p:(p.a_index,p.b_index),lambda p:0)
    pairs=tuple(ProtectedMatchedPair(p.a_index,p.b_index,p.a_extremum_index,p.b_extremum_index,p.bar_distance) for p in chosen)
    sa={p.a_index for p in pairs};sb={p.b_index for p in pairs};n=len(a)+len(b)
    return ProtectedMatchingResult(pairs,tuple(j for j,_ in a if j not in sa),tuple(j for j,_ in b if j not in sb),ia,ib,len(pairs),len(a),len(b),None if not n else str(D(2*len(pairs))/D(n)))
