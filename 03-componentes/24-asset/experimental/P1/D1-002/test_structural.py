"""Regression and counterexample tests, not runtime production code."""
import copy
import unittest
from pathlib import Path
from decimal import Decimal as D
from structural_units import causal_prefix, candle, run, check_case, Q,B,M
from synthetic_gate import read_spec,generate,detectors
from structural_integration import run as run_integrated
from reference_audit import audit

ROOT=Path(__file__).resolve().parent.parent
SPEC=ROOT/"P1_D1_002_SYNTHETIC_FIXTURE_SPEC.json"
if not SPEC.is_file(): SPEC=ROOT/"spec"/SPEC.name

class TestStructural(unittest.TestCase):
    def test_frozen_units(self):
        spec=read_spec(SPEC)
        for fid in ("F1","F2","F3"):
            for q in Q:
                for b in B:
                    for m in M:
                        self.assertEqual(check_case(spec,"4h",fid,q,b,m)["gate"],"PASS")

    def test_exact_buffer_boundary(self):
        for b in B:
            rows,swings=causal_prefix("4h","F2")
            k=len(rows); buf=D(b); p=D(110)
            # Exact boundary does not break; raw wick does breach.
            # Next close beyond boundary breaks; exact return does not reclaim.
            for c in (p+buf,p+buf+D(".01"),p-buf,p-buf-D(".01")):
                rows.append(candle("4h",len(rows),c,c+D(".1"),c-D(".1"),c))
            r=run(rows,swings,".25",b,2)
            s=swings[0];rid=f"SW-HIGH-{s.extremum_index}-{s.confirmation_index}"
            self.assertEqual([(e.bar_index-k,e.event_type) for e in r.events if e.reference_id==rid and e.bar_index>=k],[(0,"BREACH"),(1,"PCSB"),(3,"RECLAIM")])

    def test_reference_oracle_detects_missing_and_extra(self):
        spec=read_spec(SPEC);fam=next(x for x in spec["families"] if x["id"]=="S6")
        f=generate(spec,fam,spec["variants"][0],"4h")
        i=run_integrated(f.candles,next(detectors("4h")),".25","0",2)["islands"][0]
        baseline=audit(f.candles,i,"0")
        self.assertEqual((baseline["missing"],baseline["extra"],baseline["issues"]),([],[],[]))
        x=copy.deepcopy(i);x["events"].pop()
        self.assertTrue(audit(f.candles,x,"0")["missing"])
        x=copy.deepcopy(i);x["events"].append(copy.deepcopy(x["events"][-1]))
        self.assertTrue(audit(f.candles,x,"0")["extra"])
        x=copy.deepcopy(i);x["events"][0]["timestamp_us"]+=1
        self.assertIn("EVENT_TIMESTAMP",audit(f.candles,x,"0")["issues"])

    def test_range_exit_return_observed_diagnostic(self):
        spec=read_spec(SPEC);fam=next(x for x in spec["families"] if x["id"]=="S6")
        f=generate(spec,fam,spec["variants"][0],"4h")
        i=run_integrated(f.candles,next(detectors("4h")),".25","0",2)["islands"][0]
        returns=[d for d in audit(f.candles,i,"0")["diagnostics"] if d["kind"]=="POST_RANGE_EXIT_RETURN"]
        self.assertTrue(returns)
        for d in returns:
            self.assertFalse(any(e["reference_id"]==d["reference_id"] and e["event_type"]=="RECLAIM" for e in i["events"]))
        # Characterization only: the missing post-exit range reclaim is NOT approved.

    def test_protected_wick_and_return_characterization(self):
        spec=read_spec(SPEC)
        for fid in ("F1","F3"):
            for b in B:
                rows,swings=causal_prefix("4h",fid);start=len(rows)
                first=spec["unit_fixtures"][fid]["candles"][0]
                rows.append(candle("4h",len(rows),first["o"],first["h"],first["l"],first["c"]))
                # Valid wick-only crossing, strict close break, strict return.
                tail=[(106,107,104.8,106),(106,106.1,104,104.2),(106,106.1,105.9,106)] if fid=="F1" else [(94,95.2,93,94),(94,96,93.9,95.8),(94,94.1,93.9,94)]
                for c in tail: rows.append(candle("4h",len(rows),*c))
                r=run(rows,swings,".25",b,2)
                corr=swings[-1];rid=f"PROTECTED-{corr.kind}-{corr.extremum_index}-{start}"
                out=[(e.bar_index-start,e.event_type) for e in r.events if e.reference_id==rid]
                self.assertEqual(out,[(2,"COUNTER_STRUCTURAL_BREAK")])
                self.assertEqual(r.regime_by_bar[start+1],r.regime_by_bar[start])
                self.assertEqual(r.regime_by_bar[start+2],"TRANSITION")
                # Characterizes the absence of BREACH and RECLAIM, not an acceptance rule.

if __name__=="__main__": unittest.main()
