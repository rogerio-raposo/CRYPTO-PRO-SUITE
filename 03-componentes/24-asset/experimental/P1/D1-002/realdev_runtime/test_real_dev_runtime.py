import unittest, json, os
from unittest.mock import Mock,patch
from test_real_dev_pipeline import TestPipeline
import real_dev_runtime as r
import real_dev_acquirer as a
from source_contract import canonical,sha,ContractError
from real_dev_contract import source_plan

class RuntimeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):TestPipeline.setUpClass()
    def setUp(self):
        self.p=TestPipeline("test_full_pipeline");self.p.setUp();self.addCleanup(self.p.doCleanups)
        self.pin=patch.object(r,"PUBLIC_PIN",self.p.scope["signing_pub"]);self.pin.start();self.addCleanup(self.pin.stop)
        self.s=self.p.scope;self.g=self.p.grant
        self.read=lambda commit,path: canonical(r.scope_seed_doc(self.s))
        self.sign=lambda data:self.p.key.sign(data).hex()
    def test_issue_claim_seed(self):
        pg=Mock()
        g=r.issue(pg,self.s,self.sign,self.read,now=1000,expires=4400,code_sha="2"*64)
        self.assertEqual(a.check_grant(self.s,g,1000),sha(canonical(g)))
        self.assertIn("cps_realdev_control.issue(",pg.call_args.args[1])
        auth=r.Authority(pg,self.read)
        self.assertTrue(auth.assert_genesis(self.s));h=sha(canonical(g))
        pg.return_value=a.expected_claim(self.s,h)
        self.assertEqual(auth.claim(self.s,h),a.expected_claim(self.s,h))
        self.assertIn("cps_realdev_control.claim(",pg.call_args.args[1])
        e,d=r.seed_sql(self.s);self.assertIn("INSERT INTO cps_realdev_control.epoch",e)
        self.assertEqual(d.count(self.s["run_id"]),126)
        with self.assertRaises(ContractError):r.issue(pg,self.s,self.sign,lambda *_:b"x",now=1000,expires=4400,code_sha="2"*64)
        with self.assertRaises(ContractError):r.literal("x';DROP")
    def test_s3_scoped_and_conditional(self):
        pg=Mock();aws=Mock()
        st=r.Storage(pg,aws,self.s,"RW")
        key=next(iter(st.caps))
        st.put_once(key,b"abc");self.assertEqual(aws.call_args.args[1][-2:],["--if-none-match","*"])
        with self.assertRaises(ContractError):st.put_once("outside",b"x")
        ro=r.Storage(pg,aws,self.s,"RO")
        with self.assertRaises(ContractError):ro.put_once(key,b"x")
        aws.return_value=json.dumps({"IsTruncated":False,"Contents":[{"Key":key,"Size":3}]})
        self.assertEqual(st.inventory(a.prefix(self.s)),{key:3})
        aws.return_value=json.dumps({"IsTruncated":True})
        with self.assertRaises(ContractError):st.inventory(a.prefix(self.s))
        aws.return_value=json.dumps({"IsTruncated":False,"Contents":[{"Key":"other","Size":3}]})
        with self.assertRaises(ContractError):st.inventory(a.prefix(self.s))
    def test_integrated_reconciliation_and_receipt(self):
        res=self.p.run_candidate();meta=r.metadata(self.s,res);gsha=sha(canonical(self.g));claim=res["claim_head"]
        tables={r.CONTROL+".epoch":[self.s],r.CONTROL+".state":[dict(epoch_id=self.s["epoch_id"],status="CLAIMED",
            grant_sha=gsha,not_before=900,expires=4400,claim_head=claim,manifest_sha=None,receipt_sha=None)],
            r.CONTROL+".event":[dict(seq=1,action="ISSUE",event_head=gsha),dict(seq=2,action="CLAIM",event_head=claim)],
            r.DEV+".run_scope":[r.expected_scope(self.s)],
            r.DEV+".pair_scope":[{"asset":x["asset"],"month":x["month"]} for x in source_plan()]}
        tables.update({r.DEV+"."+k:v for k,v in meta.items()})
        def pg(role,q):
            table=q.split(" FROM ")[-1].split(" WHERE ")[0]
            self.assertIn(role,("control_verify","dev_verify"))
            return json.dumps(tables[table])
        writer=Mock();r.persist(writer,self.s,res)
        self.assertEqual(writer.call_count,1);self.assertIn("BEGIN;",writer.call_args.args[1])
        self.assertIn("COMMIT;",writer.call_args.args[1])
        objects=self.p.storage.objects
        def aws(mode,args):
            self.assertEqual(mode,"RO")
            if args[1]=="list-objects-v2":
                return json.dumps({"IsTruncated":False,"Contents":[{"Key":k,"Size":len(v)} for k,v in objects.items()]})
            self.assertEqual(args[1],"get-object")
            key=args[args.index("--key")+1];value=objects[key]
            from pathlib import Path
            Path(args[args.index("--range")+2]).write_bytes(value)
            return json.dumps({"ContentLength":len(value),"ContentRange":f"bytes 0-{len(value)-1}/{len(value)}"})
        st=r.Storage(pg,aws,self.s,"RO")
        receipt_body=r.reconcile(pg,st,self.s,self.g,self.p.elig,self.read,now=1000)
        receipt=r.create_receipt(self.s,self.g,receipt_body,self.sign,now=1000)
        self.assertEqual(r.verify_receipt(self.s,self.g,receipt,now=1000),sha(canonical(receipt)))
        with self.assertRaises(ContractError):r.finish(writer,self.s,self.g,receipt,"a"*40,lambda *_:False,now=1000)
        self.assertEqual(writer.call_count,1)
        r.finish(writer,self.s,self.g,receipt,"a"*40,lambda _,c,b:c=="a"*40 and b==canonical(receipt),now=1000)
        self.assertIn("cps_realdev_control.finish(",writer.call_args.args[1])
        tables[r.DEV+".manifest"][0]["raw_bytes"]+=1
        with self.assertRaises(ContractError):r.reconcile(pg,st,self.s,self.g,self.p.elig,self.read,now=1000)
        with self.assertRaises(ContractError):r.verify_receipt(self.s,self.g,receipt|{"signature":"0"*128},now=1000)
    def test_entry_disabled(self):
        with self.assertRaises(ContractError):r.live_entry()
