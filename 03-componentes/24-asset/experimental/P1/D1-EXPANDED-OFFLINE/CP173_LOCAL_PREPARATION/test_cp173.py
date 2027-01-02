"""Targeted CP173 tests; raw artifact provided by authorized private caller."""
import os,io,zipfile,unittest
from pathlib import Path
import expanded_real_preparation as old
import expanded_real_preparation_cp173 as rp
from hashlib import sha256
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p=Path(os.environ["CPS_RAW_CAPTURE"])
        assert rp.sha(p.read_bytes())=="7f3c172b515261d4641370b9517e1a5d5c7fd38f393bacd06d14234e9cb518ec"
        cls.r=next(r for r in rp.source_plan() if (r["asset"],r["month"])==("SOLUSDT","2021-12"))
        z,c=rp.names(cls.r)
        with zipfile.ZipFile(p) as f:cls.raw=f.read("raw/"+z);cls.check=f.read("raw/"+c)
    def test_old_failure_approved_exception(self):
        with self.assertRaises(old.ContractError):old.verify_archive(self.r,self.raw,self.check)
        rows,p=rp.verify_archive(self.r,self.raw,self.check)
        self.assertEqual((len(rows),p["raw_row_count"],p["quarantined_row_count"]),(743,744,1))
        q=p["quarantined_rows"][0]
        self.assertEqual(q["reason"],"SOURCE_LATE_CLOSE")
        self.assertEqual(q["source_row_sha256"],rp.LATE_CLOSE_PIN["row_sha256"])
        self.assertEqual(q["source_row_number"],557)
        self.assertNotIn(q["open_time_us"],{r["open_time_us"] for r in rows})
    def test_no_permission_without_quarantine(self):
        with self.assertRaises(rp.ContractError):rp.parse_archive("SOLUSDT","2021-12",self.raw,self.check,allow_quarantine=False)
    def test_changed_checksum_document_even_same_digest_rejected(self):
        with self.assertRaises(rp.ContractError):rp.verify_archive(self.r,self.raw,self.check+b" ")
    def test_changed_archive_with_regenerated_checksum_rejected(self):
        n,_=rp.names(self.r)
        with zipfile.ZipFile(io.BytesIO(self.raw)) as z:b=z.read(n[:-4]+".csv")
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,"w") as z:z.writestr(n[:-4]+".csv",b)
        raw=buf.getvalue();check=(sha256(raw).hexdigest()+"  "+n+"\n").encode()
        self.assertNotEqual(raw,self.raw)
        with self.assertRaises(rp.ContractError):rp.verify_archive(self.r,raw,check)
    def fixture(self,offsets):
        r=next(x for x in rp.source_plan() if (x["asset"],x["month"])==("BTCUSDT","2021-07"))
        n,_=rp.names(r);start=rp.bounds(r["month"])[0]//1000
        csv="".join(f"{start+i*3600000},100,101,99,100,1,{start+i*3600000+off},100,1,0,0,0\n" for i,off in enumerate(offsets))
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,"w") as f:f.writestr(n[:-4]+".csv",csv)
        b=buf.getvalue();return r,b,(sha256(b).hexdigest()+"  "+n+"\n").encode()
    def test_foreign_late_close_still_fails(self):
        with self.assertRaises(rp.ContractError):rp.verify_archive(*self.fixture([3599999,3600475,3599999]))
    def test_existing_quarantine_and_normal_preserved(self):
        rows,p=rp.verify_archive(*self.fixture([3599999,-1000,1000,3599999]))
        self.assertEqual(len(rows),2)
        self.assertEqual([x["reason"] for x in p["quarantined_rows"]],["SOURCE_CLOSE_BEFORE_OPEN","SOURCE_EARLY_CLOSE"])
        self.assertEqual(rp.verify_archive(*self.fixture([3599999,3599999]))[1]["row_count"],2)
if __name__=="__main__":unittest.main(verbosity=2)
