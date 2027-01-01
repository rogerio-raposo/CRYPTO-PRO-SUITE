"""Offline candle renderer and strict semicolon answer ingestion.
No real data loader; public review panels carry aliases only.
"""
import csv,io
from decimal import Decimal as D
from hashlib import sha256
from human_review import blinded_alias_map,sha256_obj
from review_sampler import answer_template
from scored_metrics import aligned

QUESTIONS=("Q1","Q2","Q3","Q4","Q5","Q6","Q7")
FIELDS=("caso",)+QUESTIONS+("Nota",)
RESPONSES={"YES","NO","INDETERMINATE"}

def read_answers(text,manifests):
    """Canonical complete CSV, quoted notes allowed (semicolon preserved).
    Never infer a missing answer or reinterpret polarity."""
    expected=list(csv.DictReader(io.StringIO(answer_template(manifests)),delimiter=";"))
    expected_ids={r["caso"] for r in expected}
    try:
        reader=csv.DictReader(io.StringIO(text.lstrip("\ufeff")),delimiter=";",strict=True)
        if tuple(reader.fieldnames or ())!=FIELDS:raise ValueError("unexpected CSV columns")
        rows={}
        for row in reader:
            if None in row or any(v is None for v in row.values()):raise ValueError("malformed CSV row; quote semicolons in notes")
            case=row["caso"]
            if case not in expected_ids or case in rows:raise ValueError("unknown or duplicate case")
            if any(row[q] not in RESPONSES for q in QUESTIONS):raise ValueError("missing or invalid review response")
            rows[case]={k:row[k] for k in FIELDS}
        if set(rows)!=expected_ids:raise ValueError("incomplete review")
    except csv.Error as e:raise ValueError("invalid CSV quoting") from e
    out={"experiment":"ASSET-P1-D1-002","mode":"OFFLINE_REHEARSAL",
         "manifest_sha256":sorted(m["manifest_sha256"] for m in manifests),
         "raw_sha256":sha256(text.encode()).hexdigest(),"answers":[rows[k] for k in sorted(rows)]}
    return out|{"sha256":sha256_obj(out)}

def prepare_panels(manifest,ordinal,rows,w,profile_runs,alias_map):
    """Synthetic-only public preparation route."""
    if any(x.get("instrument")!="SYNTHETIC_ONLY" for x in rows):raise ValueError("real review rendering disabled")
    return _prepare_admitted_panels(manifest,ordinal,rows,w,profile_runs,alias_map,instrument="SYNTHETIC_ONLY")

def _prepare_admitted_panels(manifest,ordinal,rows,w,profile_runs,alias_map,*,instrument):
    """Private shared computation; admission contract is the caller's responsibility."""
    if not rows or any(x.get("instrument")!=instrument for x in rows):raise ValueError("review instrument identity")
    if manifest.get("manifest_sha256")!=sha256_obj({k:v for k,v in manifest.items() if k!="manifest_sha256"}):raise ValueError("manifest hash mismatch")
    if alias_map!=blinded_alias_map(list(profile_runs)) or manifest["alias_map_sha256"]!=sha256_obj(alias_map):raise ValueError("alias identity")
    if type(ordinal)!=int or not 1<=ordinal<=len(manifest["cases"]):raise ValueError("invalid ordinal")
    c=manifest["cases"][ordinal-1]
    if c["status"]!="SELECTED":raise ValueError("no selected case")
    a=c["window"];selected=c["display_aliases"]
    if not 1<=len(selected)<=2 or len(set(selected))!=len(selected) or not set(selected)<=set(alias_map.values()):raise ValueError("panel scope")
    if w.timeframe!=manifest["timeframe"] or not w.start_us<a["focal_us"]<=w.end_us:raise ValueError("focal outside scoring interval")
    anchor=None;panels=[]
    for alias in selected:
        pid=next(p for p,v in alias_map.items() if v==alias)
        if profile_runs[pid]["profile_id"]!=pid:raise ValueError("profile identity mismatch")
        part=next(((bars,i) for bars,i,_,_ in aligned(rows,profile_runs[pid],w) if i["analysis_island_id"]==a["island"]),None)
        if part is None:raise ValueError("missing island")
        bars,i=part
        start=next((j for j,x in enumerate(bars) if x["open_time_us"]==a["start_us"]),None)
        end=next((j for j,x in enumerate(bars) if x["interval_end_us"]==a["focal_us"]),None)
        if start is None or end is None or end-start+1!=a["bars"]:raise ValueError("window scope")
        sub=bars[start:end+1]
        if anchor is not None and anchor!=sub:raise ValueError("unaligned candles")
        anchor=sub
        # Swings visible only when confirmed by focal. Pre-window extrema are
        # separately counted, not drawn outside the visible candle range.
        # Export only visible review fields. Internal detector method/profile,
        # volatility reference and structural buffer disclose blind parameters.
        # Replay and private evidence remain unchanged.
        swing_fields=("kind","extremum_index","extremum_open_us","price","confirmation_index","confirmation_end_us")
        sc=[{k:s[k] for k in swing_fields} for s in i["swings"] if start<=s["confirmation_index"]<=end]
        event_fields=("event_id","event_type","bar_index","timestamp_us","reference_id","reference_kind",
                      "reference_price","regime_before","detail")
        protected_fields=("snapshot_id","bar_index","timestamp_us","action","kind","extremum_index","price")
        def clean(items,index,fields):
            return [dict({k:x[k] for k in fields},display_index=x[index]-start) for x in items if start<=x[index]<=end]
        panels.append({"alias":alias,"swings":sc,"start_index":start,
                       "boundary_swings":sum(s["extremum_index"]<start for s in sc),
                       "events":clean(i["events"],"bar_index",event_fields),"protected":clean(i["protected_swings"],"bar_index",protected_fields),
                       "regimes":i["regime_by_bar"][start:end+1]})
    return {"case":f'{manifest["asset"]}-{manifest["timeframe"]}-C{ordinal:02d}',
            "candles":anchor,"panels":panels,"focal_us":a["focal_us"],"truncated":c["truncated_context"]}

def render_page(pdf,case,*,mode="SYNTHETIC_ONLY"):
    if mode not in ("SYNTHETIC_ONLY","REAL_DEV_ANALYTICAL_CANDIDATE"):raise ValueError("review render mode")
    label="SINTÉTICO" if mode=="SYNTHETIC_ONLY" else "DEV — REVISÃO CEGA"
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    from matplotlib.lines import Line2D
    from datetime import datetime,timezone
    bars=case["candles"];n=len(bars);num=len(case["panels"])
    fig,axes=plt.subplots(num,1,figsize=(13.5,8.1),sharex=True,sharey=True,squeeze=False)
    axes=axes[:,0]
    prices=[float(D(x[k])) for x in bars for k in ("low","high")]
    # Visible reference markers can be outside the candle envelope.
    prices.extend(float(D(e["reference_price"])) for p in case["panels"] for e in p["events"])
    prices.extend(float(D(v["price"])) for p in case["panels"] for v in p["protected"] if v.get("price") is not None)
    lo,hi=min(prices),max(prices);pad=max((hi-lo)*.12,abs(hi)*.002)
    for ax,p in zip(axes,case["panels"]):
        for j,x in enumerate(bars):
            o,h,l,c=(float(D(x[k])) for k in ("open","high","low","close"))
            color="#158060" if c>=o else "#ba4a45"
            ax.vlines(j,l,h,color=color,linewidth=.7)
            ax.add_patch(Rectangle((j-.29,min(o,c)),.58,max(abs(c-o),(hi-lo)*.0004),color=color,alpha=.88))
        for s in p["swings"]:
            j=s["extremum_index"]-p["start_index"];k=s["confirmation_index"]-p["start_index"]
            if j>=0:ax.scatter(j,float(D(s["price"])),marker="v" if s["kind"]=="HIGH" else "^",color="#1267ac",s=32,zorder=4)
            ax.scatter(k,float(D(bars[k]["close"])),marker="o",facecolors="none",edgecolors="#1267ac",s=24,zorder=4)
        event_markers={"BREACH":"x","PCSB":"s","CONTINUATION_BREAK":">","COUNTER_STRUCTURAL_BREAK":"X","RECLAIM":"D"}
        for e in p["events"]:
            j=e["display_index"];ax.scatter(j,float(D(e["reference_price"])),marker=event_markers[e["event_type"]],color="#9a6420",s=28,zorder=5)
        for v in p["protected"]:
            j=v["display_index"];price=v.get("price")
            if price is not None:ax.scatter(j,float(D(price)),marker="P" if v["action"].startswith("PROMOTE:") else "+",color="#793b9a",s=42,zorder=6)
        bounds=[0]+[j for j in range(1,n) if p["regimes"][j]!=p["regimes"][j-1]]+[n]
        reg_colors={"TREND_UP":"#158060","TREND_DOWN":"#ba4a45","RANGE":"#6e7b85","TRANSITION":"#d79b2b","INDETERMINATE":"#b8b8b8"}
        for start,end in zip(bounds,bounds[1:]):
            ax.axvspan(start-.5,end-.5,ymin=0,ymax=.023,alpha=.8,color=reg_colors[p["regimes"][start]],linewidth=0)
        ax.set_title(f'{p["alias"]} — confirmações na janela: {len(p["swings"])} | fronteira: {p["boundary_swings"]}',loc="left",fontsize=10)
        ax.grid(axis="y",alpha=.2);ax.set_xlim(-.8,n-.2);ax.set_ylim(lo-pad,hi+pad);ax.set_ylabel("Preço")
    ticks=list(range(0,n,max(1,n//7)))
    if n-1 not in ticks:ticks.append(n-1)
    axes[-1].set_xticks(ticks,[datetime.fromtimestamp(bars[j]["open_time_us"]/1e6,timezone.utc).strftime("%d/%m %Hh") for j in ticks],fontsize=8)
    legend=[("v","Extremo H","#1267ac"),("^","Extremo L","#1267ac"),("o","Confirmação","#1267ac")]+[(k,v,"#9a6420") for v,k in event_markers.items()]+[("P","PS promoção","#793b9a"),("+","PS clear","#793b9a")]
    fig.legend(handles=[Line2D([0],[0],marker=m,label=l,color=c,linestyle="None") for m,l,c in legend],
               loc="lower center",ncol=5,fontsize=8,bbox_to_anchor=(.5,.035),frameon=False)
    focal=datetime.fromtimestamp(case["focal_us"]/1e6,timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    fig.suptitle(f'{case["case"]} — {label} | focal {focal}'+(" | contexto truncado" if case["truncated"] else ""),fontsize=13)
    fig.text(.5,.015,"Faixa de regime: verde tendência alta · vermelho tendência baixa · cinza escuro range · dourado transição · cinza claro indeterminado",ha="center",fontsize=8)
    fig.subplots_adjust(top=.91,bottom=.16,hspace=.26,left=.07,right=.98)
    pdf.savefig(fig);plt.close(fig)
