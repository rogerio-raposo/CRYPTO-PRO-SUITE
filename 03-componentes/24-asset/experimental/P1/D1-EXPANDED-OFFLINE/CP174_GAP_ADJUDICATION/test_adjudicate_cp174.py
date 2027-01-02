import copy,unittest
from adjudicate_cp174 import H,adjudicate_cell
class GapTests(unittest.TestCase):
    def setUp(self):
        self.p=dict(asset="TEST",segment="C1",prefix_start_us=0,start_us=8*H,end_us=20*H)
        self.m=[8*H]
        self.a=[dict(open_time_us=t,interval_end_us=t+4*H,dataset_version="V",instrument="TEST",timeframe="4h",complete=t!=8*H,missing_native_open_times_us=[t] if t==8*H else [],observed_native_bars=3 if t==8*H else 4) for t in range(0,20*H,4*H)]
        self.b=[r|{"analysis_island_id":"V-4h-I001" if r["open_time_us"]<8*H else "V-4h-I002"} for r in self.a if r["complete"]]
        self.c=dict(islands={"V-4h-I001":dict(prefix_bars=2,scored_bars=0),"V-4h-I002":dict(prefix_bars=0,scored_bars=2)},expected=3,score_kept=2,missing=1,density_support="NA",minimum_bars=540)
    def run_cell(self):return adjudicate_cell(self.p,"V","4h",4*H,self.m,self.a,self.b,self.c)
    def test_exact(self):
        r=self.run_cell();self.assertEqual((r["score_kept"],r["score_lost"],len(r["islands"])),(2,1,2));self.assertEqual(r["islands"][1]["prefix_bars"],0)
    def test_bridged(self):
        self.b[-1]["analysis_island_id"]="V-4h-I001"
        with self.assertRaises(ValueError):self.run_cell()
    def test_incomplete_admitted(self):
        self.b.insert(2,self.a[2]|{"analysis_island_id":"V-4h-I001"})
        with self.assertRaises(ValueError):self.run_cell()
    def test_missing_mismatch(self):
        self.m=[]
        with self.assertRaises(ValueError):self.run_cell()
    def test_clock(self):
        self.a.pop(0)
        with self.assertRaises(ValueError):self.run_cell()
    def test_coverage(self):
        self.c["score_kept"]=3
        with self.assertRaises(ValueError):self.run_cell()
if __name__=="__main__":unittest.main()
