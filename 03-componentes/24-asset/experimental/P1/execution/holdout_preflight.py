#!/usr/bin/env python3
"""Synthetic-only offline preflight; never reads analytical HOLDOUT data."""
import argparse,json
from pathlib import Path
from decimal import Decimal
from unittest.mock import patch
from human_review import ReviewWindow, ReviewError, generate_window_diagnostics, build_review_package, sha256_obj
from holdout_review import select_holdout_cases,build_holdout_review_package
from phase_gate import authorize_phase,read_lock
from p1_profiles import build_profiles
from d1_runner import run_profile
from d1_metrics import single_profile_cell_metrics
from implementation_regression import synthetic_candles

def fixture(tf, lengths):
    source=synthetic_candles()
    step=14_400_000_000 if tf=="4h" else 86_400_000_000
    out=[]
    for j,n in enumerate(lengths):
        for i in range(n):
            row=dict(source[i%len(source)])
            row.update({"instrument":"SYNTHUSDT","timeframe":tf,"complete":True,"analysis_island_id":f"SYNTH-{j}",
              "open_time_us":1_700_000_000_000_000+(j*1000+i)*step,
              "interval_end_us":1_700_000_000_000_000+(j*1000+i+1)*step})
            out.append(row)
    return out

def make_run(records,p):
    return run_profile(records,profile_id=p.profile_id,detector={"method":p.method,**p.detector_dict()},structural=p.structural_dict())

def verify(args):
    dev=read_lock(args.dev_lock,"DEV_CANDIDATE_LOCK");val=read_lock(args.val_lock,"VAL_PROVISIONAL_LOCK")
    ids=authorize_phase("HOLDOUT",dev_lock_path=args.dev_lock,val_lock_path=args.val_lock)
    assert dev.payload_sha256=="39a664062ffed6414e517ea0146fc2d2e95cf89eecef70bb996306988bb0b01a"
    assert val.payload_sha256=="be676e5a127e68c4f2339b13e7fd52a26ffe94dab8fc2a5c8a13ddb7471fb65d"
    assert val.metrics_reference_sha256==dev.metrics_reference_sha256 and not val.pair_reference_bands
    assert ids==("M1-TF4H-w2-q0.25-b0-m2","M3-TF1D-MEDIAN_TR-n10-k2.5-q0.25-b0-m2")
    reports=[]
    for tf in ("4h","1d"):
        pid=next(p for p in ids if ("TF4H" if tf=="4h" else "TF1D") in p)
        p=next(p for method in ("M1","M2","M3") for p in build_profiles(method,tf) if p.profile_id==pid)
        ctx=120 if tf=="4h" else 90
        # odd and even sets, short island, multi-island chronological ordering
        for lengths in ([ctx+4],[ctx+3],[ctx-5],[ctx+2,ctx-10]):
            records=fixture(tf,lengths);a=make_run(records,p);b=make_run(records,p)
            assert a==b
            assert single_profile_cell_metrics(a)==single_profile_cell_metrics(b)
            assert single_profile_cell_metrics(a)["DirectTrendFlipCount"]==0
            runs={pid:a}
            w=generate_window_diagnostics(profile_runs=runs,analytical_records=records,timeframe=tf)
            assert len(w)==sum(max(1,n-ctx+1) for n in lengths)
            expected=sorted(w,key=lambda x:x.focal_timestamp_us)[(len(w)-1)//2]
            c1,c2=select_holdout_cases(w)
            assert c1["status"]=="NO_ELIGIBLE_CASE" and c2["focal_timestamp_us"]==expected.focal_timestamp_us
            assert c2["end_index"]-c2["start_index"]+1==(min(ctx,lengths[int(expected.analysis_island_id.split("-")[-1])]))
            kw=dict(review_set_id="SYNTH-HOLDOUT-"+tf,profile_runs=runs,analytical_records=records,timeframe=tf,cell_identity={"phase":"HOLDOUT","timeframe":tf})
            pkg,mapping=build_holdout_review_package(**kw,expected_profile_id=pid)
            assert (pkg,mapping)==build_holdout_review_package(**kw,expected_profile_id=pid)
            # Compare serializer against frozen serializer with the selected
            # windows injected only inside this synthetic regression.
            with patch("human_review.select_review_cases",return_value=(c1,c2)):
                original,original_map=build_review_package(**kw)
            assert (pkg,mapping)==(original,original_map)
            assert pkg["profile_aliases"]==["R01"] and mapping["alias_to_profile"]=={"R01":pid}
            assert pkg["package_sha256"]==sha256_obj({k:v for k,v in pkg.items() if k!="package_sha256"})
            assert len(pkg["cases"])==2 and len(pkg["cases"][1]["candles"])<=ctx
            assert all(x["analysis_island_id"]==expected.analysis_island_id and x["interval_end_us"]<=expected.focal_timestamp_us for x in pkg["cases"][1]["candles"])
            assert all(x["confirmation_end_us"]<=expected.focal_timestamp_us for x in pkg["cases"][1]["profiles"]["R01"]["swings"])
            reports.append({"timeframe":tf,"synthetic_island_lengths":lengths,"eligible_windows":len(w),"selected":1,"disagreement":"NO_ELIGIBLE_CASE","serializer_equivalence":"PASS","repeat":"PASS"})
            try:build_holdout_review_package(**kw,expected_profile_id="UNLOCKED");raise AssertionError("wrong id accepted")
            except ReviewError:pass
    assert all(x["status"]=="NO_ELIGIBLE_CASE" for x in select_holdout_cases([]))
    w=ReviewWindow("SYNTH",0,1,10,True,Decimal("0.1"),Decimal(0),None)
    try:select_holdout_cases([w]);raise AssertionError("unexpected comparable pair accepted")
    except ReviewError:pass
    w=ReviewWindow("SYNTH",0,1,10,True,None,Decimal(0),None)
    try:select_holdout_cases([w,w]);raise AssertionError("duplicate timestamp accepted")
    except ReviewError:pass
    return {"status":"PASS","mode":"SYNTHETIC_ONLY","lock_chain":"PASS","fixture_count":len(reports),"fixtures":reports,"empty_window":"PASS","unexpected_pair_rejected":"PASS","duplicate_focal_rejected":"PASS","unlocked_profile_rejected":"PASS","holdout_data_accessed":False}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--dev-lock",type=Path,required=True);p.add_argument("--val-lock",type=Path,required=True)
    print(json.dumps(verify(p.parse_args()),sort_keys=True,indent=2))
