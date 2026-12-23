#!/usr/bin/env python3
"""HOLDOUT-only review adapter; frozen analytical and DEV/VAL code unchanged.

Pre-access single-profile interpretation approved 2026-12-23:
highest disagreement is ineligible; preserve chronological median of the
remaining eligible causal windows, choosing the earlier middle for even N.
"""
from __future__ import annotations
from dataclasses import asdict
from typing import Mapping, Sequence
from human_review import (
    ReviewError, ReviewWindow, generate_window_diagnostics,
    blinded_alias_map, assert_reviewer_package_blinded, sha256_obj,
)

def select_holdout_cases(windows: Sequence[ReviewWindow]) -> tuple[dict,dict]:
    # Deliberately constrained to the actual one-candidate-per-timeframe lock.
    if any(w.disagreement is not None or w.event_delay_magnitude is not None for w in windows):
        raise ReviewError("Unexpected comparable pair in single-profile HOLDOUT sampling.")
    chron=sorted(windows,key=lambda w:w.focal_timestamp_us)
    if len({w.focal_timestamp_us for w in chron})!=len(chron):
        raise ReviewError("Duplicate focal timestamps in HOLDOUT cell.")
    c1={"criterion":"HIGHEST_DISAGREEMENT","status":"NO_ELIGIBLE_CASE","reason":"NO_ELIGIBLE_CANDIDATE_PAIR"}
    if not chron:
        return c1,{"criterion":"CHRONOLOGICAL_MEDIAN_NON_EXTREME","status":"NO_ELIGIBLE_CASE","reason":"NO_ELIGIBLE_CAUSAL_WINDOW"}
    # No extreme was selected; all eligible windows remain.
    picked=chron[(len(chron)-1)//2]
    return c1,{"criterion":"CHRONOLOGICAL_MEDIAN_NON_EXTREME","status":"SELECTED",**asdict(picked)}

def build_holdout_review_package(
    *,review_set_id:str,profile_runs:Mapping[str,dict],
    analytical_records:Sequence[dict],timeframe:str,cell_identity:dict,
    expected_profile_id:str,
) -> tuple[dict,dict]:
    if set(profile_runs)!={expected_profile_id}:
        raise ReviewError("HOLDOUT review must contain exactly the locked timeframe profile.")
    if cell_identity.get("phase")!="HOLDOUT" or cell_identity.get("timeframe")!=timeframe:
        raise ReviewError("HOLDOUT review identity mismatch.")
    # Extract window eligibility using the unchanged frozen implementation.
    windows=generate_window_diagnostics(profile_runs=profile_runs,analytical_records=analytical_records,timeframe=timeframe)
    cases=select_holdout_cases(windows)
    aliases=blinded_alias_map(list(profile_runs))
    records_by_island={}
    for record in analytical_records:
        if record.get("complete") is not True:
            raise ReviewError("HOLDOUT review requires complete analytical bars.")
        if record.get("timeframe")!=timeframe:
            raise ReviewError("HOLDOUT analytical timeframe mismatch.")
        records_by_island.setdefault(str(record["analysis_island_id"]),[]).append(dict(record))
    run_maps={pid:{str(x["analysis_island_id"]):x for x in run.get("islands",[])} for pid,run in profile_runs.items()}
    exported=[]
    for case in cases:
        if case["status"]!="SELECTED":
            exported.append(dict(case));continue
        iid=case["analysis_island_id"];start=int(case["start_index"]);end=int(case["end_index"])
        candles=records_by_island[iid][start:end+1]
        focal=int(case["focal_timestamp_us"])
        if not candles or int(candles[-1]["interval_end_us"])!=focal or any(int(x["interval_end_us"])>focal for x in candles):
            raise ReviewError("Invalid causal review window.")
        blinded_profiles={}
        for pid in sorted(profile_runs):
            island=run_maps[pid][iid];alias=aliases[pid]
            # Same allowed serialization and temporal filters as frozen
            # human_review.build_review_package, no new analytical output.
            blinded_profiles[alias]={
                "swings":[{k:x[k] for k in ("kind","extremum_index","extremum_open_us","price","confirmation_index","confirmation_end_us")}
                          for x in island.get("swings",[]) if int(x["confirmation_index"])<=end and int(x["extremum_index"])>=start],
                "events":[x for x in island.get("events",[]) if start<=int(x["bar_index"])<=end],
                "protected_swings":[x for x in island.get("protected_swings",[]) if start<=int(x["bar_index"])<=end],
                "regime_timeline":list(island.get("regime_by_bar",[]))[start:end+1],
            }
            if any(int(x["confirmation_end_us"])>focal for x in blinded_profiles[alias]["swings"]):
                raise ReviewError("Future swing in reviewer package.")
        exported.append({**case,"candles":candles,"profiles":blinded_profiles})
    package={"experiment_id":"ASSET-P1-D1-001","review_set_id":review_set_id,
             "cell_identity":dict(cell_identity),"timeframe":timeframe,"profile_aliases":sorted(aliases.values()),
             "cases":exported,"response_vocabulary":["YES","NO","INDETERMINATE"]}
    assert_reviewer_package_blinded(package)
    package["package_sha256"]=sha256_obj(package)
    mapping={"experiment_id":"ASSET-P1-D1-001","review_set_id":review_set_id,"alias_to_profile":{alias:pid for pid,alias in aliases.items()}}
    mapping["mapping_sha256"]=sha256_obj(mapping)
    return package,mapping
