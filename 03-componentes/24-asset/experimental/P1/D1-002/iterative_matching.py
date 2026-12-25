"""D1-002 iterative equivalent of the frozen lexicographic swing/event matcher.
Rolling DP rows avoid Python recursion; same eligibility, objective and ties.
"""
from dataclasses import dataclass
from decimal import Decimal as D
from d1_matching import (MatchedPair,MatchingResult,EventMatchedPair,EventMatchingResult,_window,_atr_eligible)
from d1_swings import wilder_atr

@dataclass(frozen=True)
class Path:
    pairs:tuple
    bars:int
    price:D
    signature:tuple
    @property
    def key(self):return (-len(self.pairs),self.bars,self.price,self.signature)

def solve(na,nb,edge,signature,dist):
    empty=Path((),0,D(0),());prev=[empty]*(nb+1)
    for i in range(na-1,-1,-1):
        cur=[empty]*(nb+1)
        for j in range(nb-1,-1,-1):
            # Preserve legacy preference on exact ties (skip A, skip B, match).
            a,b=prev[j],cur[j+1];best=a if a.key<=b.key else b
            p=edge(i,j)
            if p is not None:
                tail=prev[j+1]
                candidate=Path((p,)+tail.pairs,p.bar_distance+tail.bars,D(dist(p))+tail.price,(signature(p),)+tail.signature)
                if candidate.key<best.key:best=candidate
            cur[j]=best
        prev=cur
    return prev[0].pairs

def match_swings(swings_a,swings_b,candles,*,timeframe,mode="BASE"):
    max_bars,max_price=_window(timeframe,mode);atr=wilder_atr(candles,14)
    va=[i for i,s in enumerate(swings_a) if _atr_eligible(s.confirmation_index,atr)]
    vb=[i for i,s in enumerate(swings_b) if _atr_eligible(s.confirmation_index,atr)]
    def edge(i,j):
        ai,bi=va[i],vb[j];a,b=swings_a[ai],swings_b[bi]
        gap=abs(a.extremum_index-b.extremum_index)
        if a.kind!=b.kind or gap>max_bars:return None
        v=atr[max(a.confirmation_index,b.confirmation_index)]
        if v is None or v<=0:return None
        delta=abs(D(a.price)-D(b.price))/v
        if delta>max_price:return None
        return MatchedPair(ai,bi,a.extremum_index,b.extremum_index,gap,str(delta))
    pairs=solve(len(va),len(vb),edge,lambda p:(p.a_extremum_index,p.b_extremum_index),lambda p:p.normalized_price_distance)
    ma={p.a_index for p in pairs};mb={p.b_index for p in pairs};va_set=set(va);vb_set=set(vb)
    den=len(va)+len(vb);stable=D(1) if not den else D(2*len(pairs))/D(den)
    return MatchingResult(pairs,tuple(i for i in va if i not in ma),tuple(i for i in vb if i not in mb),
                          tuple(i for i in range(len(swings_a)) if i not in va_set),tuple(i for i in range(len(swings_b)) if i not in vb_set),
                          tuple(swings_a[i].extremum_index for i in va),tuple(swings_b[i].extremum_index for i in vb),len(pairs),len(va),len(vb),str(stable))

def match_events(events_a,events_b,candles,*,timeframe):
    max_bars,max_price=_window(timeframe,"BASE");atr=wilder_atr(candles,14)
    va=[i for i,s in enumerate(events_a) if _atr_eligible(s.bar_index,atr)]
    vb=[i for i,s in enumerate(events_b) if _atr_eligible(s.bar_index,atr)]
    def edge(i,j):
        ai,bi=va[i],vb[j];a,b=events_a[ai],events_b[bi];gap=abs(a.bar_index-b.bar_index)
        if a.event_type!=b.event_type or a.reference_kind!=b.reference_kind or gap>max_bars:return None
        v=atr[max(a.bar_index,b.bar_index)]
        if v is None or v<=0:return None
        delta=abs(D(a.reference_price)-D(b.reference_price))/v
        if delta>max_price:return None
        return EventMatchedPair(ai,bi,a.event_type,a.reference_kind,gap,str(delta))
    pairs=solve(len(va),len(vb),edge,lambda p:(p.a_index,p.b_index),lambda p:p.normalized_reference_price_distance)
    ma={p.a_index for p in pairs};mb={p.b_index for p in pairs};va_set=set(va);vb_set=set(vb);den=len(va)+len(vb)
    return EventMatchingResult(pairs,tuple(i for i in va if i not in ma),tuple(i for i in vb if i not in mb),
                               tuple(i for i in range(len(events_a)) if i not in va_set),tuple(i for i in range(len(events_b)) if i not in vb_set),
                               len(pairs),len(va),len(vb),None if not den else str(D(2*len(pairs))/D(den)))
