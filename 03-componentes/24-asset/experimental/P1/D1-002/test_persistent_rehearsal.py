import unittest,tempfile,sqlite3,concurrent.futures
from pathlib import Path
from phase_control_d1002 import *
from persistent_rehearsal import PersistentRehearsal

class DurableTest(unittest.TestCase):
    def setup_ledger(self,td):
        code=digest("test-code");fixture=digest("test-fixture");ms={p:rehearsal_manifest(p,code,fixture) for p in PHASES}
        rec={"profile_id":next(iter(profile_registry())),"reference_sha256":digest("r"),"evidence_sha256":digest("e")}
        dl=lock("DEV",[rec],manifest_sha256=ms["DEV"]["sha256"],reference_sha256=digest("ref"),review_sha256=digest("h1"))
        vl=lock("VAL",[rec],manifest_sha256=ms["VAL"]["sha256"],reference_sha256=digest("ref"),review_sha256=digest("h2"),prior=dl)
        rs={p:rehearsal_receipt(p,ms[p],l) for p,l in zip(PHASES,(None,dl,vl))}
        options=dict(key=b"TEST-ONLY-KEY-32-BYTES-000000000000",code_sha256=code,fixture_sha256=fixture,trusted_receipts={p:r["sha256"] for p,r in rs.items()})
        path=Path(td)/"ledger.sqlite";l=PersistentRehearsal(path,create=True,**options)
        return l,path,options,ms,rs,dl,vl
    def test_reopen_and_sequence(self):
        with tempfile.TemporaryDirectory() as td:
            l,path,op,ms,rs,dl,vl=self.setup_ledger(td);h=l.genesis
            for phase,prior in zip(PHASES,(None,dl,vl)):
                p={"phase":phase,"manifest":ms[phase],"receipt":rs[phase]}
                if prior:p["dev_lock"]=dl
                if phase=="HOLDOUT":p["val_lock"]=vl
                h=l.transact("BEGIN",p,expected_head=h)["head"]
                l=PersistentRehearsal(path,**op)
                with self.assertRaises(GateError):l.transact("BEGIN",p,expected_head=h)
                finish={"phase":phase,"result_sha256":digest(phase)}
                if phase in ("DEV","VAL"):finish["phase_lock"]=dl if phase=="DEV" else vl
                h=l.transact("FINISH",finish,expected_head=h)["head"]
            self.assertEqual(l.inspect(expected_head=h)["events"],6)
            with self.assertRaises(GateError):PersistentRehearsal(path,create=True,**op)
            with self.assertRaises(GateError):l.inspect(expected_head=l.genesis)
    def test_transaction_race(self):
        with tempfile.TemporaryDirectory() as td:
            l,path,op,ms,rs,_,_=self.setup_ledger(td);h=l.genesis
            p={"phase":"DEV","manifest":ms["DEV"],"receipt":rs["DEV"]}
            def attempt(_):
                try:return PersistentRehearsal(path,**op).transact("BEGIN",p,expected_head=h)
                except GateError:return None
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(attempt,range(2)))
            wins=[v for v in results if v]
            self.assertEqual(len(wins),1);self.assertEqual(l.inspect(expected_head=wins[0]["head"])["events"],1)
    def test_tamper_and_rollback(self):
        with tempfile.TemporaryDirectory() as td:
            l,path,op,ms,rs,_,_=self.setup_ledger(td)
            p={"phase":"DEV","manifest":ms["DEV"],"receipt":rs["DEV"]}
            h=l.transact("BEGIN",p,expected_head=l.genesis)["head"]
            with sqlite3.connect(path) as db:db.execute("UPDATE journal SET mac=?",(digest("forgery"),))
            with self.assertRaises(GateError):l.inspect(expected_head=h)
            with sqlite3.connect(path) as db:db.execute("DELETE FROM journal")
            with self.assertRaises(GateError):l.inspect(expected_head=h)
            with self.assertRaises(GateError):PersistentRehearsal(path,**(op|{"key":b"x"*32})).inspect(expected_head=l.genesis)
if __name__=="__main__":unittest.main()
