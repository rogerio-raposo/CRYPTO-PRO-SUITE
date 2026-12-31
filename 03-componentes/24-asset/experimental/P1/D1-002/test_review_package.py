import unittest,tempfile
from pathlib import Path
from review_package import *
from review_sampler import diagnostics,sample_group
from scored_metrics import Window,replay
from synthetic_gate import read_spec,generate,detectors
from test_structural import SPEC

class ReviewPackageTest(unittest.TestCase):
    def fixture(self):
        spec=read_spec(SPEC);f=generate(spec,spec["families"][0],spec["variants"][0],"1d")
        rows=list(f.candles);w=Window(rows[f.warmup]["open_time_us"],rows[-1]["interval_end_us"],"1d")
        ds=list(detectors("1d"))[:2]
        runs={p:replay(rows,w,profile_id=p,detector=d,structural={"q":".25","b":"0","m":"2"}) for p,d in zip(("private-a","private-b"),ds)}
        aliases=blinded_alias_map(list(runs));ws=diagnostics(rows,w,runs,"2025H1",aliases)
        m=sample_group(phase="VAL",asset="BTCUSDT",timeframe="1d",windows=ws,alias_map=aliases)
        return m,rows,w,runs,aliases
    def test_csv_strict_quoted_note_and_missing(self):
        m,*_=self.fixture();template=answer_template([m])
        lines=template.splitlines()
        done=lines[0]+"\n"+"\n".join(line.split(";")[0]+";YES;NO;NO;YES;INDETERMINATE;YES;NO;\"nota; preservada\"" for line in lines[1:])+"\n"
        r=read_answers(done,[m])
        self.assertEqual(r["answers"][0]["Nota"],"nota; preservada")
        with self.assertRaises(ValueError):read_answers(template,[m])
        with self.assertRaises(ValueError):read_answers(done+done.splitlines()[1]+"\n",[m])
    def test_visible_focal_only_and_pdf(self):
        from matplotlib.backends.backend_pdf import PdfPages
        m,rows,w,runs,aliases=self.fixture();case=prepare_panels(m,1,rows,w,runs,aliases)
        self.assertEqual(case["candles"][-1]["interval_end_us"],case["focal_us"])
        self.assertLessEqual(len(case["panels"]),2)
        self.assertTrue(all(p["alias"].startswith("R") for p in case["panels"]))
        self.assertTrue(any(p["swings"] for p in case["panels"]))
        for panel in case["panels"]:
            for swing in panel["swings"]:
                self.assertEqual(set(swing),{"kind","extremum_index","extremum_open_us","price",
                                            "confirmation_index","confirmation_end_us"})
            for event in panel["events"]+panel["protected"]:
                self.assertNotIn("buffer",event)
        self.assertTrue(any("profile_id" in s for r in runs.values()
                            for island in r["islands"] for s in island["swings"]))
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"synthetic.pdf"
            with PdfPages(path) as pdf:render_page(pdf,case)
            self.assertTrue(path.read_bytes().startswith(b"%PDF-"))
            import fitz
            with fitz.open(path) as doc:
                self.assertEqual(len(doc),1);page=doc[0];tx=page.get_text()
                self.assertIn("SINTÉTICO",tx);self.assertNotIn("private-a",tx)
                pix=page.get_pixmap();self.assertGreater(pix.width,500)
        with self.assertRaises(ValueError):prepare_panels(m,1,rows,w,runs,{"private-a":"R99","private-b":"R98"})

if __name__=="__main__":unittest.main()
