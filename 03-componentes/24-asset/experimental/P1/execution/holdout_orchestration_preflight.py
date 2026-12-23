#!/usr/bin/env python3
"""Synthetic-only end-to-end orchestrator regression; writes temporary fictional candles."""
import argparse,json,tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from holdout_preflight import fixture
from holdout_orchestrator import run_cell,aggregate,ASSETS,TIMEFRAMES,SEGMENTS

def validate(dev:Path,val:Path):
    with tempfile.TemporaryDirectory(prefix="SYNTHETIC_ONLY_") as td:
        root=Path(td);data=root/"synthetic-data";cells=root/"cells";cells.mkdir()
        for asset in ASSETS:
            for tf in TIMEFRAMES:
                ctx=120 if tf=="4h" else 90
                for j,seg in enumerate(SEGMENTS):
                    src=fixture(tf,[ctx+3])
                    for row in src:
                        row["instrument"]=asset
                        row["analysis_island_id"]=seg+"-SYNTHETIC-ONLY"
                        row["open_time_us"]+=j*10**15
                        row["interval_end_us"]+=j*10**15
                    dest=data/"holdout"/seg/asset;dest.mkdir(parents=True,exist_ok=True)
                    (dest/("analytical_4h.jsonl" if tf=="4h" else "analytical_1d.jsonl")).write_text("".join(json.dumps(r)+"\n" for r in src))
                kw=dict(dev_lock=dev,val_lock=val,data_root=data,asset=asset,timeframe=tf,output=cells/f"holdout-cell-{asset}-{tf}.json")
                c=run_cell(SimpleNamespace(**kw));assert c==run_cell(SimpleNamespace(**kw))
                assert len(c["candidate_ids"])==1 and c["pair_metrics"]=={} and c["pair_flags"]=={}
        a=aggregate(SimpleNamespace(dev_lock=dev,val_lock=val,cell_root=cells,output_root=root/"out-a"))
        b=aggregate(SimpleNamespace(dev_lock=dev,val_lock=val,cell_root=cells,output_root=root/"out-b"))
        assert a==b and a["review_case_count"]==8 and a["pair_flag_count"]==0
        ma=json.loads((root/"out-a"/"HOLDOUT_HUMAN_REVIEW_MANIFEST.json").read_text())
        assert ma["omitted_disagreement_case_count"]==8 and ma["selected_case_count"]==8
        for name in (root/"out-a").rglob("*.json"):
            assert name.read_bytes()==(root/"out-b"/name.relative_to(root/"out-a")).read_bytes()
        # Unavailable/mismatched lock must reject before reading dataset.
        with patch("holdout_orchestrator.read_jsonl",side_effect=AssertionError("opened data before gate")) as read:
            try:run_cell(SimpleNamespace(dev_lock=dev,val_lock=root/"missing.json",data_root=data,asset=ASSETS[0],timeframe=TIMEFRAMES[0],output=root/"bad.json"))
            except RuntimeError:pass
            else:raise AssertionError("missing VAL lock accepted")
            assert not read.called
        return {"status":"PASS","mode":"SYNTHETIC_ONLY","cell_count":8,"cell_repeat":"PASS","aggregate_repeat":"PASS",
                "selected_case_count":8,"omitted_disagreement_case_count":8,"pairwise_status":a["pairwise_status"],"gate_before_read":"PASS","holdout_data_accessed":False}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--dev-lock",type=Path,required=True);p.add_argument("--val-lock",type=Path,required=True)
    a=p.parse_args();print(json.dumps(validate(a.dev_lock,a.val_lock),sort_keys=True,indent=2))
