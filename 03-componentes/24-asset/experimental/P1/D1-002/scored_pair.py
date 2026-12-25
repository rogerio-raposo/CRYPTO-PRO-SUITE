"""Paired scored comparison using pinned BASE matcher and full causal ATR.
No phase loader or tuning; protected underlying matches may use causal prefix.
"""
from collections import Counter
from dataclasses import replace
from decimal import Decimal as D
from d1_metrics import _eligible_event_tokens,_lcs_length,type7_quantile
from d1_matching import match_protected_promotions
from iterative_matching import match_swings,match_events
from d1_swings import Swing
from d1_structure import StructuralEvent,ProtectedSwingSnapshot
from scored_metrics import aligned,single,Metric,MetricError

def pair_metric(num,a,b,*,direction="LOWER",mode="DICE",den=None):
    total=a+b
    if not total or den==0:return Metric(None,num,0,None,"NA","NO_DENOMINATOR",direction,True)
    if mode=="DICE":value=D(2*num)/D(total);resolution=min(D(1),D(2)/D(total));support_den=total
    elif mode=="ORDER":value=D(num)/D(den);resolution=D(1)/D(den);support_den=den
    elif mode=="RATE":value=D(num)/D(den);resolution=D(1)/D(den);support_den=den
    else:raise ValueError("unknown comparison metric")
    valid=a>=5 and b>=5
    return Metric(value,num,support_den,resolution,"VALID" if valid else "INCONCLUSIVE","OK" if valid else "PAIR_BELOW_MINIMUM",direction,True)

def pair(rows,run_a,run_b,w):
    totals=Counter();event_delays=[];scopes=[]
    a_parts=list(aligned(rows,run_a,w));b_parts=list(aligned(rows,run_b,w))
    if len(a_parts)!=len(b_parts):raise MetricError("pair island mismatch")
    for (bars,a,lo,hi),(bars_b,b,lo_b,hi_b) in zip(a_parts,b_parts):
        if (bars,lo,hi)!=(bars_b,lo_b,hi_b):raise MetricError("pair scope mismatch")
        if lo==hi:continue
        def objects(i):
            all_sw=[Swing(**x) for x in i["swings"]]
            # Coverage comparison excludes pre-window extrema even when
            # confirmation is scored. ATR is calculated on original bars.
            sw=[s for s in all_sw if lo<=s.extremum_index<=s.confirmation_index<hi]
            ev=[StructuralEvent(**e) for e in i["events"] if lo<=e["bar_index"]<hi]
            ps=[ProtectedSwingSnapshot(**p) for p in i["protected_swings"] if lo<=p["bar_index"]<hi and p["action"].startswith("PROMOTE:")]
            return all_sw,sw,ev,ps
        all_a,sa,ea,pa=objects(a);all_b,sb,eb,pb=objects(b)
        for mode in ("STRICT","BASE","WIDE"):
            mat=match_swings(sa,sb,bars,timeframe=w.timeframe,mode=mode)
            for k,v in (("m",mat.match_count),("a",mat.eligible_count_a),("b",mat.eligible_count_b),("warmup_a",len(mat.comparison_ineligible_a)),("warmup_b",len(mat.comparison_ineligible_b))):totals[mode+"_"+k]+=v
        # Full-context BASE for eligible *scored promotions*: a prefix
        # underlying swing is state evidence, not a scored swing count.
        context=match_swings(all_a,all_b,bars,timeframe=w.timeframe)
        pm=match_protected_promotions(pa,pb,context,timeframe=w.timeframe)
        if any(x.b_index>=y.b_index for x,y in zip(pm.matched_pairs,pm.matched_pairs[1:])):
            raise MetricError("legacy PS matching violates monotonicity; HOLD")
        em=match_events(ea,eb,bars,timeframe=w.timeframe)
        for prefix,mat in (("PS",pm),("EV",em)):
            for k,v in (("m",mat.match_count),("a",mat.eligible_count_a),("b",mat.eligible_count_b),("warmup_a",len(mat.comparison_ineligible_a)),("warmup_b",len(mat.comparison_ineligible_b))):totals[prefix+"_"+k]+=v
        ta,tb=_eligible_event_tokens(ea,bars),_eligible_event_tokens(eb,bars)
        totals["LCS"]+=_lcs_length(ta,tb);totals["ORDER_DEN"]+=max(len(ta),len(tb))
        event_delays.extend(x.bar_distance for x in em.matched_pairs)
        scopes.append({"island_id":a["analysis_island_id"],"scored_bars":hi-lo,
                       "boundary_a":sum(s.extremum_index<lo<=s.confirmation_index<hi for s in all_a),
                       "boundary_b":sum(s.extremum_index<lo<=s.confirmation_index<hi for s in all_b),
                       "promotion_prefix_underlying_a":sum(p.extremum_index<lo for p in pa),
                       "promotion_prefix_underlying_b":sum(p.extremum_index<lo for p in pb)})
    def dice(k):return pair_metric(totals[k+"_m"],totals[k+"_a"],totals[k+"_b"])
    metrics={f"SwingStability_{k}":dice(k) for k in ("STRICT","BASE","WIDE")}
    metrics.update(ProtectedSwingStability=dice("PS"),EventStability=dice("EV"),
                   EventOrderConsistency=pair_metric(totals["LCS"],totals["EV_a"],totals["EV_b"],mode="ORDER",den=totals["ORDER_DEN"]))
    # Inherited value denominator sums island maxima; DF01 resolution uses
    # max aggregated eligible counts explicitly. Record both.
    if max(totals["EV_a"],totals["EV_b"]):
        metrics["EventOrderConsistency"]=replace(metrics["EventOrderConsistency"],resolution=D(1)/D(max(totals["EV_a"],totals["EV_b"])))
    ca=single(rows,run_a,w)["counts"];cb=single(rows,run_b,w)["counts"]
    # Density orientation uses scored coverage universe, not prefix extrema.
    na,nb=totals["BASE_a"],totals["BASE_b"];un_a,un_b=na-totals["BASE_m"],nb-totals["BASE_m"]
    if ca["interior_swings"]==cb["interior_swings"]:
        metrics["FragmentationIndicator"]=Metric(None,None,0,None,"NA","EQUAL_DENSITY","UPPER",True)
        metrics["OmissionIndicator"]=metrics["FragmentationIndicator"]
    else:
        high_a=ca["interior_swings"]>cb["interior_swings"]
        metrics["FragmentationIndicator"]=pair_metric(un_a if high_a else un_b,na,nb,direction="UPPER",mode="RATE",den=na if high_a else nb)
        metrics["OmissionIndicator"]=pair_metric(un_b if high_a else un_a,na,nb,direction="UPPER",mode="RATE",den=nb if high_a else na)
    return {"metrics":metrics,"eligible_counts":dict(totals),"scopes":scopes,
            "unmatched_a":un_a,"unmatched_b":un_b,
            "event_delay_median":type7_quantile(event_delays,".50"),"event_delay_p90":type7_quantile(event_delays,".90"),
            "event_delay_iqr":None if not event_delays else type7_quantile(event_delays,".75")-type7_quantile(event_delays,".25"),
            "event_delay_support":"NA" if not event_delays else "VALID" if len(event_delays)>=5 and totals["EV_a"]>=5 and totals["EV_b"]>=5 else "INCONCLUSIVE"}

def safe_pair(rows,run_a,run_b,w):
    try:return {"status":"COMPUTED","result":pair(rows,run_a,run_b,w)}
    except RecursionError:return {"status":"INCONCLUSIVE","reason":"MATCHER_RECURSION_LIMIT","result":None}
