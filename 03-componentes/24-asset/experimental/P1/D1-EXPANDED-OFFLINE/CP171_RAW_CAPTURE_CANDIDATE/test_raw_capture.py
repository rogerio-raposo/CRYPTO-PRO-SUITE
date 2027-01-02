import tempfile,time,pathlib,unittest
from unittest.mock import patch
from raw_capture import capture
import expanded_transport as tr
import expanded_real_preparation as rp
class Tests(unittest.TestCase):
    def run_capture(self,fetch,*,limit=None):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"new";events=[]
            def go():
                return capture(p,run_id="synthetic",github_sha="synthetic",github_run_id="synthetic",deadline=time.monotonic()+15,fetch=fetch,emit=events.append)
            if limit is None:r=go()
            else:
                with patch.object(rp,"RAW_CAP",limit):r=go()
            files={str(x.relative_to(p)):x.read_bytes() for x in p.rglob("*") if x.is_file() and x.name!="capture-receipt.json"}
            self.assertEqual(r["inventory"],{n:{"sha256":rp.sha(x),"size":len(x)} for n,x in files.items()})
            self.assertFalse(r["semantic_validation_performed"]);self.assertFalse(r["checksum_validation_performed"]);self.assertFalse(r["formal_execution_authorized"])
            return r,events
    def test_full_raw_without_semantic_claim(self):
        calls=[]
        def fake(url,cap,deadline):calls.append(url);return b"synthetic not a ZIP"
        r,e=self.run_capture(fake)
        self.assertEqual((r["raw_count"],r["calls_started"],r["pairs_captured"]),(264,264,132))
        self.assertEqual(r["status"],"FULL_RAW_RECEIVED_UNVALIDATED")
        self.assertEqual(len(set(calls)),264);self.assertEqual(r["failure"],None)
    def test_partial_no_retry_and_evidence(self):
        calls=[]
        def fake(url,cap,deadline):
            calls.append(url)
            if len(calls)==194:raise tr.TransportFault(tr.Failure.HTTP_ACCESS_DENIED)
            return b"fixture"
        r,e=self.run_capture(fake)
        self.assertEqual((r["raw_count"],r["calls_started"],r["pairs_captured"]),(193,194,96))
        self.assertEqual(r["failure"],dict(ordinal=97,kind="ZIP",stage="HTTP_ACCESS_DENIED"))
        self.assertEqual(r["status"],"PARTIAL_RAW_RECEIVED_UNVALIDATED")
        self.assertEqual(len(set(calls)),194)
    def test_cap_before_extra_request(self):
        calls=[]
        def fake(url,cap,deadline):calls.append(url);return b"x"
        r,e=self.run_capture(fake,limit=3)
        self.assertEqual((r["raw_count"],r["raw_bytes"],r["calls_started"]),(3,3,3))
        self.assertEqual(r["failure"],dict(ordinal=2,kind="ZIP",stage="BODY_LENGTH_OR_CAP"))
    def test_oversized_adapter_return_not_written(self):
        r,e=self.run_capture(lambda u,cap,deadline:b"x"*(cap+1))
        self.assertEqual(r["raw_count"],0)
        self.assertEqual(r["failure"],dict(ordinal=1,kind="CHECKSUM",stage="BODY_LENGTH_OR_CAP"))
if __name__=="__main__":unittest.main(verbosity=2)
