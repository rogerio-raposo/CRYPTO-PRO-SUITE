import unittest
from itertools import product
from d1_matching import match_swings as old_swings,match_events as old_events
from iterative_matching import match_swings,match_events
from d1_swings import Swing
from d1_structure import StructuralEvent
from structural_units import candle
from synthetic_gate import read_spec,generate,detectors,TF_US
from structural_integration import run
from d1_runner import split_analysis_islands
from test_structural import SPEC

class TestIterative(unittest.TestCase):
    def test_fixture_exact_equivalence(self):
        spec=read_spec(SPEC)
        for tf in TF_US:
            ds={}
            for d in detectors(tf):ds.setdefault(d["method"],[]).append(d)
            for method,fam,var in product(ds,spec["families"],spec["variants"]):
                f=generate(spec,fam,var,tf); a,b=[run(f.candles,d,".25","0",2) for d in ds[method][:2]]
                for (_,bars),ia,ib in zip(split_analysis_islands(f.candles),a["islands"],b["islands"]):
                    sa,sb=([Swing(**s) for s in i["swings"]] for i in (ia,ib))
                    ea,eb=([StructuralEvent(**e) for e in i["events"]] for i in (ia,ib))
                    for mode in ("STRICT","BASE","WIDE"):
                        self.assertEqual(match_swings(sa,sb,bars,timeframe=tf,mode=mode),old_swings(sa,sb,bars,timeframe=tf,mode=mode))
                    self.assertEqual(match_events(ea,eb,bars,timeframe=tf),old_events(ea,eb,bars,timeframe=tf))
    def test_dense_stress(self):
        rows=[candle("4h",i,100,101,99,100) for i in range(1500)]
        swings=[Swing("HIGH" if i%2==0 else "LOW",j,rows[j]["open_time_us"],"101" if i%2==0 else "99",j+1,rows[j+1]["interval_end_us"],"UNIT","UNIT") for i,j in enumerate(range(14,1414,2))]
        a=match_swings(swings,swings,rows,timeframe="4h")
        self.assertEqual(a.match_count,700)
        self.assertEqual(a.swing_stability,"1")
        self.assertEqual([(p.a_index,p.b_index) for p in a.matched_pairs],[(i,i) for i in range(700)])
        # event dataclass fields are explicit; dense event case is independent of swing count.
        ev=[StructuralEvent(event_id=str(i),event_type="PCSB",bar_index=j,timestamp_us=rows[j]["interval_end_us"],reference_id=f"R{i}",reference_kind="HIGH",reference_price="100",buffer="0",regime_before="INDETERMINATE",detail="UNIT") for i,j in enumerate(range(14,1414,2))]
        e=match_events(ev,ev,rows,timeframe="4h")
        self.assertEqual(e.match_count,700);self.assertEqual(e.event_stability,"1")

if __name__=="__main__":unittest.main()
