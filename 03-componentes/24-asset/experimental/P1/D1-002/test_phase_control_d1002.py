import unittest,copy
from phase_control_d1002 import *

class PhaseControlTest(unittest.TestCase):
    def setup(self):
        h=digest("fixture");code=digest("code")
        ms={p:rehearsal_manifest(p,code,h) for p in PHASES}
        pid=next(iter(profile_registry()))
        rec={"profile_id":pid,"reference_sha256":digest("r"),"evidence_sha256":digest("e")}
        dl=lock("DEV",[rec],manifest_sha256=ms["DEV"]["sha256"],reference_sha256=digest("ref"),review_sha256=digest("review1"))
        vl=lock("VAL",[rec],manifest_sha256=ms["VAL"]["sha256"],reference_sha256=digest("ref"),review_sha256=digest("review2"),prior=dl)
        rs={p:rehearsal_receipt(p,ms[p],l) for p,l in zip(PHASES,(None,dl,vl))}
        machine=Rehearsal(code_sha256=code,fixture_sha256=h,trusted_receipts={p:r["sha256"] for p,r in rs.items()})
        return machine,ms,rs,dl,vl
    def test_calendar(self):
        self.assertEqual([len(plan(p)) for p in PHASES],[32,16,16])
        val=scope("VAL")[("BTCUSDT","1d","2025H1")]
        self.assertEqual(val.start_us-90*DAY,utc_us("2024-10-03"))
        self.assertEqual(scope("HOLDOUT")[("BTCUSDT","4h","2026JUNOCT")].end_us,utc_us("2026-11-01"))
    def test_happy_path_and_repeat(self):
        m,ms,rs,dl,vl=self.setup()
        with self.assertRaises(GateError):m.begin("HOLDOUT",ms["HOLDOUT"],rs["HOLDOUT"],dev_lock=dl,val_lock=vl)
        self.assertEqual(m.begin("DEV",ms["DEV"],rs["DEV"])["status"],"REHEARSAL_ONLY")
        with self.assertRaises(GateError):m.begin("DEV",ms["DEV"],rs["DEV"])
        m.finish("DEV",result_sha256=digest("done"),phase_lock=dl)
        self.assertEqual(len(m.begin("VAL",ms["VAL"],rs["VAL"],dev_lock=dl)["candidates"]),1)
        m.finish("VAL",result_sha256=digest("done2"),phase_lock=vl)
        m.begin("HOLDOUT",ms["HOLDOUT"],rs["HOLDOUT"],dev_lock=dl,val_lock=vl)
        m.finish("HOLDOUT",result_sha256=digest("done3"))
    def test_tampered_manifest_receipt_and_locks(self):
        m,ms,rs,dl,vl=self.setup()
        tam=copy.deepcopy(ms["DEV"]);tam["cells"][0]["end_us"]+=DAY
        with self.assertRaises(GateError):m.begin("DEV",tam,rs["DEV"])
        tam=seal({k:v for k,v in tam.items() if k!="sha256"})
        with self.assertRaises(GateError):m.begin("DEV",tam,rs["DEV"])
        rec=seal({k:v for k,v in (rs["DEV"]|{"extra":"forged"}).items() if k!="sha256"})
        with self.assertRaises(GateError):m.begin("DEV",ms["DEV"],rec)
        changed=dl["records"][0]|{"reference_sha256":digest("mutate")}
        with self.assertRaises(GateError):lock("VAL",[changed],manifest_sha256=ms["VAL"]["sha256"],reference_sha256=dl["reference_sha256"],review_sha256=digest("r"),prior=dl)
        m.begin("DEV",ms["DEV"],rs["DEV"]);m.finish("DEV",result_sha256=digest("done"),phase_lock=dl)
        forged=seal({k:v for k,v in (dl|{"review_sha256":digest("changed")}).items() if k!="sha256"})
        with self.assertRaises(GateError):m.begin("VAL",ms["VAL"],rs["VAL"],dev_lock=forged)
    def test_formal_never_calls_loader(self):
        called=[]
        with self.assertRaises(GateError):formal_access("DEV",loader=lambda:called.append(1))
        self.assertEqual(called,[])

if __name__=="__main__":unittest.main()
