#!/usr/bin/env python3
"""Formal HOLDOUT orchestration. Only explicit invocation after operational approval.
Frozen analytical code, single-reference bands and locked identities are unchanged.
"""
from __future__ import annotations
import argparse,json
from pathlib import Path
from phase_gate import authorize_phase,read_lock
from d1_runner import run_profile,assert_no_cross_island_objects
from d1_metrics import single_profile_cell_metrics
from holdout_review import build_holdout_review_package
from val_orchestrator import (EXPERIMENT_ID,CODE_VERSION,DATA_VERSION,ASSETS,TIMEFRAMES,
  frozen_catalog,detector_from_profile,compare_single,count_flags,canonical_bytes,sha256_obj,jsonable,read_jsonl)

SEGMENTS=("HOLD-01","HOLD-02")
EXPECTED_DEV="39a664062ffed6414e517ea0146fc2d2e95cf89eecef70bb996306988bb0b01a"
EXPECTED_VAL="be676e5a127e68c4f2339b13e7fd52a26ffe94dab8fc2a5c8a13ddb7471fb65d"
EXPECTED_IDS=("M1-TF4H-w2-q0.25-b0-m2","M3-TF1D-MEDIAN_TR-n10-k2.5-q0.25-b0-m2")

def verify_locks(dev_path:Path,val_path:Path):
    ids=authorize_phase("HOLDOUT",dev_lock_path=dev_path,val_lock_path=val_path)
    dev=read_lock(dev_path,"DEV_CANDIDATE_LOCK");val=read_lock(val_path,"VAL_PROVISIONAL_LOCK")
    if (dev.payload_sha256!=EXPECTED_DEV or val.payload_sha256!=EXPECTED_VAL or ids!=EXPECTED_IDS
            or val.metrics_reference_sha256!=dev.metrics_reference_sha256 or val.pair_reference_bands):
        raise RuntimeError("Unexpected immutable HOLDOUT lock identity.")
    return val

def run_cell(args):
    # Gate before any analytical access.
    lock=verify_locks(Path(args.dev_lock),Path(args.val_lock))
    if args.asset not in ASSETS or args.timeframe not in TIMEFRAMES:raise RuntimeError("Unknown cell.")
    catalog=frozen_catalog()
    ids=[p for p in lock.candidate_ids if catalog[p].timeframe==args.timeframe]
    if len(ids)!=1:raise RuntimeError("Expected exactly one frozen candidate per timeframe.")
    pid=ids[0];p=catalog[pid];rec=next(x for x in lock.candidate_records if x["profile_id"]==pid)
    run={"profile_id":pid,"islands":[]};records=[];metrics={};flags={};blockers=[]
    for seg in SEGMENTS:
        filename="analytical_4h.jsonl" if args.timeframe=="4h" else "analytical_1d.jsonl"
        cell=read_jsonl(Path(args.data_root)/"holdout"/seg/args.asset/filename)
        if not cell or any(x.get("instrument")!=args.asset or x.get("timeframe")!=args.timeframe
          or x.get("complete") is not True or not str(x.get("analysis_island_id","")).startswith(seg+"-") for x in cell):
            raise RuntimeError("HOLDOUT input identity mismatch.")
        a=run_profile(cell,profile_id=pid,detector=detector_from_profile(p),structural=p.structural_dict())
        b=run_profile(cell,profile_id=pid,detector=detector_from_profile(p),structural=p.structural_dict())
        if a!=b or a["run_sha256"]!=b["run_sha256"]:raise RuntimeError("Nondeterministic HOLDOUT replay.")
        assert_no_cross_island_objects(a)
        m=single_profile_cell_metrics(a)
        if int(m.get("DirectTrendFlipCount",0)):blockers.append({"profile_id":pid,"segment":seg,"type":"DIRECT_TREND_FLIP","count":m["DirectTrendFlipCount"]})
        metrics[seg]=jsonable(m);flags[seg]=compare_single(metrics[seg],rec["single_reference_bands"])
        records.extend(cell);run["islands"].extend(a["islands"])
    result={"experiment_id":EXPERIMENT_ID,"phase":"HOLDOUT","code_version":CODE_VERSION,"data_package_version":DATA_VERSION,
      "dev_lock_sha256":EXPECTED_DEV,"val_lock_sha256":EXPECTED_VAL,"asset":args.asset,"timeframe":args.timeframe,
      "segments":list(SEGMENTS),"candidate_ids":[pid],"single_metrics":{pid:metrics},"single_flags":{pid:flags},
      "pair_metrics":{},"pair_flags":{},"pairwise_status":"NOT_APPLICABLE_NO_ELIGIBLE_CANDIDATE_PAIR",
      "hard_blockers":blockers,"profile_runs":{pid:run},"analytical_records":records,"flag_count":count_flags(flags)}
    result["result_sha256"]=sha256_obj(result)
    Path(args.output).write_bytes(canonical_bytes(result))
    return result

def aggregate(args):
    lock=verify_locks(Path(args.dev_lock),Path(args.val_lock))
    files=sorted(Path(args.cell_root).rglob("holdout-cell-*.json"))
    cells=[json.loads(x.read_text()) for x in files]
    if len(cells)!=8 or {(c["asset"],c["timeframe"]) for c in cells}!={(a,t) for a in ASSETS for t in TIMEFRAMES}:raise RuntimeError("Expected eight distinct HOLDOUT cells.")
    flags={p:[] for p in lock.candidate_ids};blockers=[];index=[]
    root=Path(args.output_root);pd=root/"human_review"/"packages";md=root/"human_review"/"mappings"
    pd.mkdir(parents=True,exist_ok=True);md.mkdir(parents=True,exist_ok=True)
    catalog=frozen_catalog()
    for c in sorted(cells,key=lambda x:(x["asset"],x["timeframe"])):
        if c["result_sha256"]!=sha256_obj({k:v for k,v in c.items() if k!="result_sha256"}):raise RuntimeError("Cell hash mismatch.")
        a,t=c["asset"],c["timeframe"]
        pid=next(p for p in lock.candidate_ids if catalog[p].timeframe==t)
        if (c["phase"]!="HOLDOUT" or c["dev_lock_sha256"]!=EXPECTED_DEV or c["val_lock_sha256"]!=EXPECTED_VAL
            or c["code_version"]!=CODE_VERSION or c["data_package_version"]!=DATA_VERSION or c["candidate_ids"]!=[pid] or c["segments"]!=list(SEGMENTS)
            or c["pair_flags"] or c["pair_metrics"]):raise RuntimeError("Cell identity mismatch.")
        blockers.extend({"asset":a,"timeframe":t,**h} for h in c["hard_blockers"])
        for seg,ff in c["single_flags"][pid].items():
            for metric,v in ff.items():
                sub=[(f"{metric}.{ev}",f) for ev,f in v.items()] if metric=="EventDensity" else [(metric,v)]
                for k,f in sub:
                    if f["status"]=="OUT_OF_BAND":flags[pid].append({"asset":a,"timeframe":t,"segment":seg,"metric":k,"detail":f})
        review_id=f"HOLDOUT-{a}-{t.upper()}"
        package,mapping=build_holdout_review_package(review_set_id=review_id,profile_runs=c["profile_runs"],analytical_records=c["analytical_records"],
            timeframe=t,cell_identity={"phase":"HOLDOUT","asset":a,"timeframe":t,"segments":list(SEGMENTS)},expected_profile_id=pid)
        (pd/f"{review_id}.json").write_bytes(canonical_bytes(package));(md/f"{review_id}.json").write_bytes(canonical_bytes(mapping))
        index.append({"review_set_id":review_id,"asset":a,"timeframe":t,"selected_cases":sum(x["status"]=="SELECTED" for x in package["cases"]),
          "criteria":[{"criterion":x["criterion"],"status":x["status"],**({"reason":x["reason"]} if "reason" in x else {})} for x in package["cases"]],
          "package_sha256":package["package_sha256"],"mapping_sha256":mapping["mapping_sha256"]})
    # Same recurrence semantics as formal VAL aggregator, no pairwise inference.
    recurrent=[]
    for pid,ff in flags.items():
        by_metric={};by_cell={}
        for f in ff:
            by_metric.setdefault((f["timeframe"],f["metric"]),set()).add(f["asset"])
            by_cell.setdefault((f["asset"],f["timeframe"],f["segment"]),set()).add(f["metric"].split(".")[0])
        for (tf,metric),aas in sorted(by_metric.items()):
            if len(aas)>=2:recurrent.append({"profile_id":pid,"rule":"SAME_METRIC_2PLUS_ASSETS_SAME_TIMEFRAME","timeframe":tf,"metric":metric,"assets":sorted(aas)})
        for (a,t,seg),metrics in sorted(by_cell.items()):
            groups=set()
            for k in metrics:
                if k=="SwingDensity":groups.add("SWING")
                elif k.startswith("ConfirmationDelay"):groups.add("DELAY")
                elif k in {"RegimeChurn","ShortLivedRegimeRate","TransitionUtilization","IndeterminateRate"}:groups.add("REGIME")
                elif k in {"ProtectedTurnover","MissingProtectedRate"}:groups.add("PROTECTED")
                elif k=="EventDensity":groups.add("EVENT")
            if len(groups)>=2:recurrent.append({"profile_id":pid,"rule":"MULTIPLE_STRUCTURAL_LAYERS_SAME_CELL","asset":a,"timeframe":t,"segment":seg,"layers":sorted(groups)})
    manifest={"experiment_id":EXPERIMENT_ID,"phase":"HOLDOUT","dev_lock_sha256":EXPECTED_DEV,"val_lock_sha256":EXPECTED_VAL,
      "review_sets":index,"review_set_count":len(index),"target_case_count":16,"selected_case_count":sum(x["selected_cases"] for x in index),
      "omitted_disagreement_case_count":8,"blinding_status":"ALIASES_ONLY_IDENTITY_INFERABLE_SINGLE_PROFILE"}
    manifest["review_manifest_sha256"]=sha256_obj(manifest)
    summary={"experiment_id":EXPERIMENT_ID,"phase":"HOLDOUT","dev_lock_sha256":EXPECTED_DEV,"val_lock_sha256":EXPECTED_VAL,
      "status":"HARD_BLOCKER_REQUIRES_ADJUDICATION" if blockers else "AWAITING_HUMAN_REVIEW",
      "candidate_ids":list(lock.candidate_ids),"hard_blockers":blockers,"candidate_single_flag_counts":{p:len(v) for p,v in flags.items()},
      "recurrent_degradation_signals":recurrent,"pair_flag_count":0,"pairwise_status":"NOT_APPLICABLE_NO_ELIGIBLE_CANDIDATE_PAIR",
      "review_manifest_sha256":manifest["review_manifest_sha256"],"review_case_count":manifest["selected_case_count"]}
    summary["result_sha256"]=sha256_obj(summary)
    for n,obj in (("HOLDOUT_QUANTITATIVE_SUMMARY.json",summary),("HOLDOUT_SINGLE_FLAGS.json",flags),("HOLDOUT_PAIR_FLAGS.json",[]),("HOLDOUT_HUMAN_REVIEW_MANIFEST.json",manifest)):
        (root/n).write_bytes(canonical_bytes(obj))
    return summary

def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest="command",required=True)
    for command in ("cell","aggregate"):
        q=sub.add_parser(command);q.add_argument("--dev-lock",required=True);q.add_argument("--val-lock",required=True)
        if command=="cell":
            q.add_argument("--data-root",required=True);q.add_argument("--asset",choices=ASSETS,required=True);q.add_argument("--timeframe",choices=TIMEFRAMES,required=True);q.add_argument("--output",required=True)
        else:q.add_argument("--cell-root",required=True);q.add_argument("--output-root",required=True)
    a=p.parse_args();r=run_cell(a) if a.command=="cell" else aggregate(a)
    print(json.dumps({"result_sha256":r["result_sha256"]},indent=2))
if __name__=="__main__":main()
