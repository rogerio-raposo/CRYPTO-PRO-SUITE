import unittest
from decimal import Decimal as D
from review_sampler import *
from scored_metrics import Window,replay
from synthetic_gate import read_spec,generate,detectors
from test_structural import SPEC

class ReviewSamplerTest(unittest.TestCase):
    def make(self,i,pairs=(),delays=(),bars=120):
        e=(i+120)*TF_US["4h"]
        return ReviewWindow("2025H1","I",e-bars*TF_US["4h"],e,bars,("R01","R02","R03"),pairs,delays)
    def select(self,ws):
        return sample_group(phase="VAL",asset="BTCUSDT",timeframe="4h",windows=ws,alias_map={"a":"R01","b":"R02","c":"R03"})
    def test_highest_pair_and_distinct_lower_median(self):
        windows=[self.make(i,(("R01","R02",D(".9") if i==4 else D(".1")),)) for i in range(5)]
        r=self.select(windows)
        self.assertEqual(r["cases"][0]["window"]["focal_us"],windows[4].focal_us)
        self.assertEqual(r["cases"][1]["window"]["focal_us"],windows[1].focal_us)
        self.assertEqual(r["cases"][1]["display_aliases"],("R03",))
        self.assertEqual(r,self.select(list(reversed(windows))))
        self.assertTrue(answer_template([r]).startswith("caso;Q1;Q2;Q3;Q4;Q5;Q6;Q7;Nota\n"))
    def test_fallback_no_duplicate_and_truncated(self):
        full=self.make(0,delays=(("R02",D(5)),));short=self.make(1,pairs=(("R01","R02",D(1)),),bars=119)
        r=self.select([short,full]);self.assertEqual(r["cases"][0]["diagnostic"],"MAX_DELAY_P90")
        self.assertEqual(r["cases"][1]["status"],"NO_ELIGIBLE_CASE")
        r=self.select([short]);self.assertTrue(r["cases"][0]["truncated_context"])
        self.assertEqual(self.select([])["cases"][0]["status"],"NO_ELIGIBLE_CASE")
    def test_actual_synthetic_windows_no_future(self):
        spec=read_spec(SPEC);f=generate(spec,spec["families"][0],spec["variants"][0],"1d")
        rows=list(f.candles);w=Window(rows[f.warmup]["open_time_us"],rows[-1]["interval_end_us"],"1d")
        d=next(detectors("1d"));runs={"test":replay(rows,w,profile_id="test",detector=d,structural={"q":".25","b":"0","m":"2"})}
        aliases=blinded_alias_map(list(runs));windows=diagnostics(rows,w,runs,"2025H1",aliases)
        self.assertTrue(all(x.bars==90 and w.start_us<x.focal_us<=w.end_us for x in windows))
        r=sample_group(phase="VAL",asset="BTCUSDT",timeframe="1d",windows=windows,alias_map=aliases)
        self.assertEqual(r["cases"][0]["diagnostic"],"MAX_DELAY_P90")
        self.assertNotEqual(r["cases"][0]["window"]["focal_us"],r["cases"][1]["window"]["focal_us"])

if __name__=="__main__":unittest.main()
