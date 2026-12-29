import json, os, unittest
from pathlib import Path
from unittest.mock import patch
import runner as r, protocol as p
class RunnerTest(unittest.TestCase):
    def setUp(self):
        self.s=p.make_scope("SYNTH-INT-MOCK","1"*32,r.code_hash(),"2"*40)
        self.g="3"*64;self.c=p.claim_head(self.s,self.g)
        self.pairs=p.plan(r.ROOT/"plan.json")
    def test_scope_and_metadata(self):
        files,m=p.materialize(self.s,self.g,self.c,self.pairs)
        scope={"run_id":self.s["run_id"],"scope_sha":self.s["scope_sha"],"mode":"SYNTHETIC_ONLY","phase":"DEV","is_authorization":False,"prefix":r.prefix(self.s)}
        pp=[{"asset":a,"month":v} for a,v in self.pairs]
        mf=[{"claim_head":self.c,"manifest_sha":p.sha(p.canon(m)),"archive_count":124}]
        for rows in [[scope],[]]:
            with patch.object(r,"json_rows",side_effect=[rows,pp,m["archives"],mf]):
                if rows:r.verify_metadata(self.s,self.c,m)
                else:
                    with self.assertRaises(ValueError):r.verify_metadata(self.s,self.c,m)
        with patch.object(r,"json_rows",side_effect=[[scope],pp,m["archives"][:-1],mf]):
            with self.assertRaises(ValueError):r.verify_metadata(self.s,self.c,m)
    def test_control(self):
        state={"status":"CLAIMED","grant_sha":self.g,"claim_head":self.c}
        ep={k:v for k,v in self.s.items() if k!="authorization"}|{"is_authorization":False}
        with patch.object(r,"state",return_value=state),patch.object(r,"json_rows",return_value=[ep]):
            self.assertEqual(r.validate_control(self.s,self.g,self.c,"CLAIMED"),state)
        with patch.object(r,"state",return_value=state),patch.object(r,"json_rows",return_value=[ep|{"is_authorization":True}]):
            with self.assertRaises(ValueError):r.validate_control(self.s,self.g,self.c,"CLAIMED")
    def test_identity(self):
        with patch.object(r,"sql",return_value="cps_int54_claim_login|cps_int54_claim_login|cps_asset|false"):r.login("claim")
        with patch.object(r,"sql",return_value="cps_admin|cps_admin|cps_asset|true"):
            with self.assertRaises(ValueError):r.login("claim")
    def test_inventory_guard(self):
        good={"Contents":[{"Key":r.prefix(self.s)+"manifest.json","Size":10}],"IsTruncated":False}
        with patch.object(r,"aws",return_value=json.dumps(good).encode()): self.assertEqual(r.inventory(self.s,"RO"),{r.prefix(self.s)+"manifest.json":10})
        bad=[good|{"IsTruncated":True}, {"Contents":[{"Key":"other/file","Size":1}]},{"Contents":[{"Key":r.prefix(self.s)+"x","Size":p.CAP+1}]}]
        for x in bad:
            with patch.object(r,"aws",return_value=json.dumps(x).encode()):
                with self.assertRaises(ValueError):r.inventory(self.s,"RO")
    def test_genesis(self):
        with patch.object(r,"head",return_value=self.s["seed_git_sha"]),patch.object(r,"anchor_content",return_value=r.genesis(self.s)):r.ensure_genesis(self.s)
        with patch.object(r,"head",return_value="3"*40):
            with self.assertRaises(ValueError):r.ensure_genesis(self.s)
    def test_runtime_compatibility(self):
        from types import SimpleNamespace
        results=[SimpleNamespace(returncode=0,stdout=b"OpenSSL 3.0.13",stderr=b""),SimpleNamespace(returncode=0,stdout=b"psql (PostgreSQL) 16.8",stderr=b""),SimpleNamespace(returncode=0,stdout=b"aws-cli/2.27.1",stderr=b"")]
        with patch.dict(os.environ,{"RUNNER_OS":"Linux","RUNNER_ARCH":"X64"}),patch("shutil.which",return_value="/usr/bin/tool"),patch.object(r.subprocess,"run",side_effect=results):
            r.runtime_check()
        with patch.dict(os.environ,{"RUNNER_OS":"Linux","RUNNER_ARCH":"X64"}),patch("shutil.which",return_value=None):
            with self.assertRaises(ValueError):r.runtime_check()
    def test_no_unapproved_runner(self):
        with patch.dict(os.environ,{},clear=True):
            with self.assertRaises(ValueError):r.guard(self.s)
if __name__=="__main__":unittest.main(verbosity=2)
