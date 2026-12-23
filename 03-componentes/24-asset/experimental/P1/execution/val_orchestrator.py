#!/usr/bin/env python3
"""Formal VAL orchestration for ASSET-P1-D1-001.

Consumes only DEV-locked candidates and frozen DEV reference bands.
Holdout is never accessed.
"""

from __future__ import annotations

import argparse
import hashlib
import itertools
import json
from dataclasses import asdict, is_dataclass
from decimal import Decimal
from pathlib import Path
from typing import Mapping

from d1_metrics import pairwise_cell_metrics, single_profile_cell_metrics
from d1_runner import run_profile
from human_review import build_review_package
from p1_profiles import build_profiles
from phase_gate import authorize_phase, read_lock


EXPERIMENT_ID="ASSET-P1-D1-001"
CODE_VERSION="ASSET-P1-D1-CODE-0.1.1"
DATA_VERSION="ASSET-P1-DATA-0.2.0"
VAL_SEGMENTS=("VAL-01","VAL-02")
ASSETS=("BTCUSDT","ETHUSDT","SOLUSDT","XRPUSDT")
TIMEFRAMES=("4h","1d")


class ValExecutionError(RuntimeError):
    pass


def jsonable(value):
    if isinstance(value,Decimal):
        return str(value)
    if is_dataclass(value):
        return jsonable(asdict(value))
    if isinstance(value,dict):
        return {str(k):jsonable(v) for k,v in value.items()}
    if isinstance(value,(list,tuple,set)):
        return [jsonable(v) for v in value]
    return value


def canonical_bytes(obj) -> bytes:
    return (json.dumps(jsonable(obj),ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n").encode("utf-8")


def sha256_obj(obj) -> str:
    return hashlib.sha256(canonical_bytes(obj)).hexdigest()


def read_jsonl(path: Path) -> list[dict]:
    out=[]
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            v=json.loads(line)
            if not isinstance(v,dict):
                raise ValExecutionError(f"Non-object JSONL record in {path}")
            out.append(v)
    return out


def analytical_path(root: Path,segment: str,asset: str,timeframe: str) -> Path:
    suffix="analytical_4h.jsonl" if timeframe=="4h" else "analytical_1d.jsonl"
    return root/"val"/segment/asset/suffix


def load_cell(root: Path,asset: str,segment: str,timeframe: str) -> list[dict]:
    p=analytical_path(root,segment,asset,timeframe)
    if not p.exists():
        raise ValExecutionError(f"Missing VAL analytical file: {p}")
    records=read_jsonl(p)
    if not records:
        raise ValExecutionError(f"Empty VAL analytical file: {p}")
    if any(str(x.get("instrument"))!=asset for x in records):
        raise ValExecutionError(f"Instrument mismatch: {p}")
    return records


def detector_from_profile(profile) -> dict:
    d=profile.detector_dict()
    if profile.method=="M1":
        return {"method":"M1","window":d["window"]}
    if profile.method=="M2":
        return {"method":"M2","percentage":d["percentage"]}
    if profile.method=="M3":
        return {"method":"M3","estimator":d["estimator"],"window":d["window"],"multiplier":d["multiplier"]}
    raise ValExecutionError(f"Unsupported method: {profile.method}")


def frozen_catalog() -> dict:
    out={}
    for tf in TIMEFRAMES:
        for method in ("M1","M2","M3"):
            for p in build_profiles(method,tf):
                out[p.profile_id]=p
    return out


def pair_key(a: str,b: str) -> str:
    x,y=sorted((a,b))
    return f"{x}|||{y}"


def compare_scalar(value,bands: Mapping) -> dict:
    if bands.get("status")!="VALID" or value is None:
        return {"status":"NOT_FLAGGED","reason":"NO_VALID_COMPARISON","value":jsonable(value)}
    v=Decimal(str(value))
    low=bands.get("lower")
    high=bands.get("upper")
    if low is not None and v < Decimal(str(low)):
        return {"status":"OUT_OF_BAND","direction":"LOW","value":str(v),"fence":str(low)}
    if high is not None and v > Decimal(str(high)):
        return {"status":"OUT_OF_BAND","direction":"HIGH","value":str(v),"fence":str(high)}
    return {"status":"IN_BAND","value":str(v)}


def compare_single(metrics: dict,bands: dict) -> dict:
    out={}
    for metric,band in bands.items():
        if metric=="EventDensity":
            events={}
            for event_type,event_band in band.items():
                value=metrics.get("EventDensity",{}).get(event_type,Decimal("0"))
                events[event_type]=compare_scalar(value,event_band)
            out[metric]=events
        else:
            out[metric]=compare_scalar(metrics.get(metric),band)
    return out


def compare_pair(metrics: dict,bands: dict) -> dict:
    return {metric:compare_scalar(metrics.get(metric),band) for metric,band in bands.items()}


def count_flags(value) -> int:
    if isinstance(value,dict):
        n=1 if value.get("status")=="OUT_OF_BAND" else 0
        return n+sum(count_flags(v) for k,v in value.items() if k!="status")
    if isinstance(value,list):
        return sum(count_flags(v) for v in value)
    return 0


def command_cell(args) -> int:
    data_root=Path(args.data_root)
    dev_lock_path=Path(args.dev_lock)
    allowed=authorize_phase("VAL",dev_lock_path=dev_lock_path)
    lock=read_lock(dev_lock_path,"DEV_CANDIDATE_LOCK")
    if lock.payload_sha256!="39a664062ffed6414e517ea0146fc2d2e95cf89eecef70bb996306988bb0b01a":
        raise ValExecutionError("Unexpected DEV Candidate Lock identity.")

    catalog=frozen_catalog()
    pids=[pid for pid in allowed if catalog[pid].timeframe==args.timeframe]
    if len(pids)!=9:
        raise ValExecutionError(f"Expected 9 locked candidates for {args.timeframe}, got {len(pids)}")

    records_by_segment={}
    runs_by_pid={pid:{"profile_id":pid,"islands":[]} for pid in pids}
    single={pid:{} for pid in pids}
    hard_blockers=[]

    for segment in VAL_SEGMENTS:
        records=load_cell(data_root,args.asset,segment,args.timeframe)
        records_by_segment[segment]=records
        for pid in pids:
            p=catalog[pid]
            a=run_profile(records,profile_id=pid,detector=detector_from_profile(p),structural=p.structural_dict())
            b=run_profile(records,profile_id=pid,detector=detector_from_profile(p),structural=p.structural_dict())
            if a.get("run_sha256")!=b.get("run_sha256") or jsonable(a)!=jsonable(b):
                raise ValExecutionError(f"Nondeterministic VAL run: {args.asset}/{args.timeframe}/{segment}/{pid}")
            m=single_profile_cell_metrics(a)
            if int(m.get("DirectTrendFlipCount",0))!=0:
                hard_blockers.append({"profile_id":pid,"segment":segment,"type":"DIRECT_TREND_FLIP","count":m["DirectTrendFlipCount"]})
            single[pid][segment]=jsonable(m)
            runs_by_pid[pid]["islands"].extend(a.get("islands",[]))

    pairs={}
    for a,b in itertools.combinations(sorted(pids),2):
        key=pair_key(a,b)
        pairs[key]={}
        for segment in VAL_SEGMENTS:
            # Build segment-local run shells from the combined cached islands.
            prefix=f"{segment}-"
            ra={"profile_id":a,"islands":[x for x in runs_by_pid[a]["islands"] if str(x["analysis_island_id"]).startswith(prefix)]}
            rb={"profile_id":b,"islands":[x for x in runs_by_pid[b]["islands"] if str(x["analysis_island_id"]).startswith(prefix)]}
            pairs[key][segment]=jsonable(pairwise_cell_metrics(ra,rb,records_by_segment[segment],timeframe=args.timeframe))

    lock_records={x["profile_id"]:x for x in lock.candidate_records}
    single_flags={}
    for pid in pids:
        single_flags[pid]={}
        bands=lock_records[pid]["single_reference_bands"]
        for segment in VAL_SEGMENTS:
            single_flags[pid][segment]=compare_single(single[pid][segment],bands)

    pair_flags={}
    for key,segments in pairs.items():
        bands=lock.pair_reference_bands.get(key)
        if bands is None:
            raise ValExecutionError(f"Missing frozen pair reference band: {key}")
        pair_flags[key]={segment:compare_pair(metrics,bands) for segment,metrics in segments.items()}

    result={
        "experiment_id":EXPERIMENT_ID,
        "phase":"VAL",
        "stage":"VAL_CELL",
        "code_version":CODE_VERSION,
        "data_package_version":DATA_VERSION,
        "dev_lock_sha256":lock.payload_sha256,
        "asset":args.asset,
        "timeframe":args.timeframe,
        "segments":list(VAL_SEGMENTS),
        "candidate_ids":sorted(pids),
        "single_metrics":single,
        "pair_metrics":pairs,
        "single_flags":single_flags,
        "pair_flags":pair_flags,
        "hard_blockers":hard_blockers,
        "profile_runs":runs_by_pid,
        "analytical_records":[r for segment in VAL_SEGMENTS for r in records_by_segment[segment]],
    }
    result["flag_count"]=count_flags(single_flags)+count_flags(pair_flags)
    result["result_sha256"]=sha256_obj(result)
    Path(args.output).write_bytes(canonical_bytes(result))
    print(json.dumps({"asset":args.asset,"timeframe":args.timeframe,"candidate_count":len(pids),"flag_count":result["flag_count"],"hard_blocker_count":len(hard_blockers),"result_sha256":result["result_sha256"]},indent=2))
    return 0


def command_aggregate(args) -> int:
    dev_lock_path=Path(args.dev_lock)
    allowed=authorize_phase("VAL",dev_lock_path=dev_lock_path)
    lock=read_lock(dev_lock_path,"DEV_CANDIDATE_LOCK")
    cell_files=sorted(Path(args.cell_root).rglob("val-cell-*.json"))
    if len(cell_files)!=8:
        raise ValExecutionError(f"Expected 8 VAL cell outputs, found {len(cell_files)}")
    cells=[json.loads(p.read_text(encoding="utf-8")) for p in cell_files]
    identities={(x["asset"],x["timeframe"]) for x in cells}
    expected={(a,tf) for a in ASSETS for tf in TIMEFRAMES}
    if identities!=expected:
        raise ValExecutionError(f"VAL cell identity mismatch: {identities}")

    hard_blockers=[{"asset":c["asset"],"timeframe":c["timeframe"],**h} for c in cells for h in c.get("hard_blockers",[])]
    # Aggregate candidate-specific single metric flags by asset/timeframe/segment.
    candidate_flags={pid:[] for pid in allowed}
    for c in cells:
        for pid,segments in c["single_flags"].items():
            for segment,metrics in segments.items():
                for metric,value in metrics.items():
                    if metric=="EventDensity":
                        for ev,v in value.items():
                            if v.get("status")=="OUT_OF_BAND":
                                candidate_flags[pid].append({"asset":c["asset"],"timeframe":c["timeframe"],"segment":segment,"metric":f"EventDensity.{ev}","detail":v})
                    elif value.get("status")=="OUT_OF_BAND":
                        candidate_flags[pid].append({"asset":c["asset"],"timeframe":c["timeframe"],"segment":segment,"metric":metric,"detail":value})

    # Pair flags are retained as diagnostics; candidate removal is not decided pre-review.
    pair_flag_records=[]
    for c in cells:
        for key,segments in c["pair_flags"].items():
            for segment,metrics in segments.items():
                for metric,v in metrics.items():
                    if v.get("status")=="OUT_OF_BAND":
                        pair_flag_records.append({"asset":c["asset"],"timeframe":c["timeframe"],"segment":segment,"pair":key,"metric":metric,"detail":v})

    recurrent=[]
    for pid,flags in candidate_flags.items():
        by_metric={}
        for f in flags:
            by_metric.setdefault((f["timeframe"],f["metric"]),set()).add(f["asset"])
        for (tf,metric),assets in sorted(by_metric.items()):
            if len(assets)>=2:
                recurrent.append({"profile_id":pid,"rule":"SAME_METRIC_2PLUS_ASSETS_SAME_TIMEFRAME","timeframe":tf,"metric":metric,"assets":sorted(assets)})
        by_asset_metric={}
        for f in flags:
            by_asset_metric.setdefault((f["asset"],f["metric"]),set()).add(f["timeframe"])
        for (asset,metric),tfs in sorted(by_asset_metric.items()):
            if len(tfs)>=2:
                recurrent.append({"profile_id":pid,"rule":"SAME_METRIC_BOTH_TIMEFRAMES_SAME_ASSET","asset":asset,"metric":metric,"timeframes":sorted(tfs)})
        by_cell={}
        for f in flags:
            by_cell.setdefault((f["asset"],f["timeframe"],f["segment"]),set()).add(f["metric"].split(".")[0])
        for (asset,tf,segment),layers in sorted(by_cell.items()):
            # Independent layers: swing, delay, regime/state, protected, event density.
            groups=set()
            for metric in layers:
                if metric=="SwingDensity": groups.add("SWING")
                elif metric.startswith("ConfirmationDelay"): groups.add("DELAY")
                elif metric in {"RegimeChurn","ShortLivedRegimeRate","TransitionUtilization","IndeterminateRate"}: groups.add("REGIME")
                elif metric in {"ProtectedTurnover","MissingProtectedRate"}: groups.add("PROTECTED")
                elif metric=="EventDensity": groups.add("EVENT")
            if len(groups)>=2:
                recurrent.append({"profile_id":pid,"rule":"MULTIPLE_STRUCTURAL_LAYERS_SAME_CELL","asset":asset,"timeframe":tf,"segment":segment,"layers":sorted(groups)})

    out_root=Path(args.output_root)
    pkg_dir=out_root/"human_review"/"packages"
    map_dir=out_root/"human_review"/"mappings"
    pkg_dir.mkdir(parents=True,exist_ok=True)
    map_dir.mkdir(parents=True,exist_ok=True)
    review_index=[]
    for c in sorted(cells,key=lambda x:(x["asset"],x["timeframe"])):
        review_id=f"VAL-{c['asset']}-{c['timeframe'].upper()}"
        package,mapping=build_review_package(
            review_set_id=review_id,
            profile_runs=c["profile_runs"],
            analytical_records=c["analytical_records"],
            timeframe=c["timeframe"],
            cell_identity={"phase":"VAL","asset":c["asset"],"timeframe":c["timeframe"],"segments":list(VAL_SEGMENTS)},
        )
        (pkg_dir/f"{review_id}.json").write_bytes(canonical_bytes(package))
        (map_dir/f"{review_id}.json").write_bytes(canonical_bytes(mapping))
        selected=sum(1 for case in package.get("cases",[]) if case.get("status")=="SELECTED")
        review_index.append({"review_set_id":review_id,"asset":c["asset"],"timeframe":c["timeframe"],"selected_cases":selected,"package_sha256":package["package_sha256"],"mapping_sha256":mapping["mapping_sha256"]})

    manifest={"experiment_id":EXPERIMENT_ID,"phase":"VAL","dev_lock_sha256":lock.payload_sha256,"review_sets":review_index,"review_set_count":len(review_index),"selected_case_count":sum(x["selected_cases"] for x in review_index)}
    manifest["review_manifest_sha256"]=sha256_obj(manifest)
    (out_root/"VAL_HUMAN_REVIEW_MANIFEST.json").write_bytes(canonical_bytes(manifest))

    summary={
        "experiment_id":EXPERIMENT_ID,
        "phase":"VAL",
        "status":"AWAITING_HUMAN_REVIEW" if not hard_blockers else "HARD_BLOCKER_REQUIRES_ADJUDICATION",
        "dev_lock_sha256":lock.payload_sha256,
        "candidate_count":len(allowed),
        "hard_blockers":hard_blockers,
        "candidate_single_flag_counts":{pid:len(v) for pid,v in sorted(candidate_flags.items())},
        "pair_flag_count":len(pair_flag_records),
        "recurrent_degradation_signals":recurrent,
        "review_manifest_sha256":manifest["review_manifest_sha256"],
        "review_set_count":manifest["review_set_count"],
        "review_case_count":manifest["selected_case_count"],
    }
    summary["result_sha256"]=sha256_obj(summary)
    (out_root/"VAL_QUANTITATIVE_SUMMARY.json").write_bytes(canonical_bytes(summary))
    (out_root/"VAL_SINGLE_FLAGS.json").write_bytes(canonical_bytes(candidate_flags))
    (out_root/"VAL_PAIR_FLAGS.json").write_bytes(canonical_bytes(pair_flag_records))
    print(json.dumps(summary,indent=2,sort_keys=True))
    return 0


def main() -> int:
    parser=argparse.ArgumentParser()
    sub=parser.add_subparsers(dest="command",required=True)
    p=sub.add_parser("cell")
    p.add_argument("--data-root",required=True)
    p.add_argument("--dev-lock",required=True)
    p.add_argument("--asset",choices=ASSETS,required=True)
    p.add_argument("--timeframe",choices=TIMEFRAMES,required=True)
    p.add_argument("--output",required=True)
    p=sub.add_parser("aggregate")
    p.add_argument("--dev-lock",required=True)
    p.add_argument("--cell-root",required=True)
    p.add_argument("--output-root",required=True)
    args=parser.parse_args()
    if args.command=="cell":
        return command_cell(args)
    if args.command=="aggregate":
        return command_aggregate(args)
    raise SystemExit("unknown command")


if __name__=="__main__":
    raise SystemExit(main())

# formal-val-trigger: 2026-12-23
