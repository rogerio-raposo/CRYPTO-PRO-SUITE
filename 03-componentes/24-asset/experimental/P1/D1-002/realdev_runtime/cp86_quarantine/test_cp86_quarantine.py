"""Pure synthetic fixtures; authentic CP85 evidence used only for timestamp/count/pin assertions."""
import csv,gzip,io,json,unittest,zipfile,tempfile
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch
import source_contract as sc
import source_pins as pins
import real_dev_contract as prod
import real_dev_verifier as ver
import real_dev_acquirer as acq
import real_dev_runtime as runtime
PAIR=prod.source_plan()[4]
REAL= pins.read_registry()
ROOT=Path(__file__).resolve().parent

def fields(a,b=None):
    return [str(a),"100","102","99","101","1",str(a+3599999 if b is None else b),"120","2","0","0","0"]
def fixture(pair,rows):
    z,_=prod.names(pair); f=io.StringIO(newline="")
    csv.writer(f,lineterminator="\n").writerows(rows)
    out=io.BytesIO()
    with zipfile.ZipFile(out,"w",compression=zipfile.ZIP_DEFLATED) as a:
        a.writestr(zipfile.ZipInfo(z[:-4]+".csv"),f.getvalue(),compress_type=zipfile.ZIP_DEFLATED)
    raw=out.getvalue();return raw,(sc.sha(raw)+"  "+z+"\n").encode()
def provenance(i,row,reason):
    return {"source_row_number":i,"open_time_us":int(row[0])*1000,"source_close_time_us":int(row[6])*1000,"reason":reason,"source_row_sha256":sc.sha(sc.canonical(row))}
def entry(pair,raw,check,n=1,q=()):
    return {"asset":pair["asset"],"month":pair["month"],"zip_sha256":sc.sha(raw),"checksum_sha256":sc.sha(check),"zip_bytes":len(raw),"checksum_bytes":len(check),"rows":n,"valid_rows":n-len(q),"quarantined_rows":list(q)}
@contextmanager
def synthetic_registry(entries):
    # Test-only fixture; production has no override from environment, CLI or transport.
    data={"kind":"CP85_OWNER_APPROVED_DEV_SOURCE_PINS","inventory_sha256":"a"*64,"plan_sha256":pins.PLAN_SHA,
          "entries":[entries.get((p["asset"],p["month"]),REAL[p["asset"],p["month"]]) for p in prod.source_plan()]}
    raw=sc.canonical(data)
    with tempfile.TemporaryDirectory() as d:
        f=Path(d)/"synthetic.json";f.write_bytes(raw)
        with patch.object(pins,"REGISTRY_PATH",f),patch.object(pins,"REGISTRY_SHA",sc.sha(raw)),patch.object(pins,"INVENTORY_SHA","a"*64):
            yield f

class Policy(unittest.TestCase):
    def setUp(self):self.a=sc.bounds(PAIR["month"])[0]//1000
    def test_real_registry_and_bindings(self):
        self.assertEqual(len(REAL),124);self.assertEqual(sum(x["rows"] for x in REAL.values()),90572)
        self.assertEqual(sum(x["valid_rows"] for x in REAL.values()),90556)
        self.assertEqual(sum(len(x["quarantined_rows"]) for x in REAL.values()),16)
        self.assertEqual(sum(r["reason"]=="SOURCE_EARLY_CLOSE" for x in REAL.values() for r in x["quarantined_rows"]),12)
        self.assertTrue(all(Path(m.__file__).resolve().parent==ROOT for m in (pins,prod,ver,sc)))
        self.assertIs(acq.verify_archive,prod.verify_archive);self.assertIs(acq.prepare_dataset,prod.prepare_dataset);self.assertIs(runtime.verify_preparation,ver.verify_preparation)
        # No synthetic ZIP can pass the authentic pinned snapshot.
        z,c=fixture(PAIR,[fields(self.a)])
        for fn in (prod.verify_archive,ver._parse):
            with self.assertRaisesRegex(sc.ContractError,"CP86 ZIP source drift"):fn(PAIR,z,c)
    def compare(self,rows,q):
        z,c=fixture(PAIR,rows);e=entry(PAIR,z,c,len(rows),q)
        with synthetic_registry({(PAIR["asset"],PAIR["month"]):e}):
            a,m=prod.verify_archive(PAIR,z,c);b,n=ver._parse(PAIR,z,c)
            self.assertEqual((a,m),(b,n));self.assertEqual(m["quarantined_rows"],q);return a,m
    def test_two_classes_strict(self):
        rows=[fields(self.a),fields(self.a+3600000,self.a+3600000-1),fields(self.a+7200000,self.a+7200000+2454773),fields(self.a+10800000)]
        q=[provenance(2,rows[1],"SOURCE_CLOSE_BEFORE_OPEN"),provenance(3,rows[2],"SOURCE_EARLY_CLOSE")]
        a,m=self.compare(rows,q);self.assertEqual(len(a),2)
        self.assertEqual([r["open_time_us"] for r in a],[self.a*1000,(self.a+10800000)*1000])
        z,c=fixture(PAIR,rows)
        with self.assertRaises(sc.ContractError):sc.parse_archive(PAIR["asset"],PAIR["month"],z,c)
    def test_early_edges(self):
        for offset in (1,3599998):
            rows=[fields(self.a),fields(self.a+3600000,self.a+3600000+offset)]
            self.compare(rows,[provenance(2,rows[1],"SOURCE_EARLY_CLOSE")])
    def reject(self,rows):
        z,c=fixture(PAIR,rows);e=entry(PAIR,z,c)
        with synthetic_registry({(PAIR["asset"],PAIR["month"]):e}):
            for fn in (prod.verify_archive,ver._parse):
                with self.subTest(fn=fn.__name__),self.assertRaises(sc.ContractError) as cm:fn(PAIR,z,c)
                self.assertNotIn("CP86",str(cm.exception),"parser must reject independently of pin check")
    def test_fatal_close_equal_late_wrong_month_unit_width(self):
        a=self.a+3600000
        for b in (a,a+3600000,self.a-1,a*1000,str(a+1800000).zfill(14)):
            self.reject([fields(self.a),fields(a,b)])
    def test_fatal_order_even_after_quarantined(self):
        a=self.a+3600000
        self.reject([fields(self.a),fields(a,a+1),fields(a)])
        self.reject([fields(self.a),fields(a,a+1),fields(a-1)])
    def test_fatal_open_scope_alignment(self):
        self.reject([fields(self.a),fields(self.a+3600001,self.a+3600002)])
        self.reject([fields(self.a),fields(sc.bounds(PAIR["month"])[1]//1000)])
    def test_fatal_other_fields_and_empty(self):
        a=self.a+3600000
        for i,v in ((2,"0"),(5,"-1"),(8,"one")):
            r=fields(a,a+1);r[i]=v;self.reject([fields(self.a),r])
        self.reject([fields(self.a),fields(a,a+1)[:-1]])
        self.reject([fields(a,a+1)])
    def test_hash_drift_even_with_valid_new_checksum(self):
        z,c=fixture(PAIR,[fields(self.a)]);e=entry(PAIR,z,c)
        raw,new=fixture(PAIR,[fields(self.a+3600000)])
        with synthetic_registry({(PAIR["asset"],PAIR["month"]):e}):
            for fn in (prod.verify_archive,ver._parse):
                with self.assertRaisesRegex(sc.ContractError,"ZIP source drift"):fn(PAIR,raw,new)
                with self.assertRaisesRegex(sc.ContractError,"checksum source drift"):fn(PAIR,z,c.replace(b"  ",b" *"))
    def test_registry_tamper_and_provenance_mismatch(self):
        z,c=fixture(PAIR,[fields(self.a)])
        e=entry(PAIR,z,c)
        with synthetic_registry({(PAIR["asset"],PAIR["month"]):e}) as f:
            f.write_bytes(f.read_bytes()+b" ")
            for fn in (prod.verify_archive,ver._parse):
                with self.assertRaisesRegex(sc.ContractError,"registry hash"):fn(PAIR,z,c)
        with synthetic_registry({(PAIR["asset"],PAIR["month"]):e|{"rows":2,"valid_rows":2}}):
            for fn in (prod.verify_archive,ver._parse):
                with self.assertRaisesRegex(sc.ContractError,"provenance mismatch"):fn(PAIR,z,c)
    def test_native_scope_and_checksum_still_fatal(self):
        z,c=fixture(PAIR,[fields(self.a)])
        e=entry(PAIR,z,b"bad")
        with synthetic_registry({(PAIR["asset"],PAIR["month"]):e}):
            for fn in (prod.verify_archive,ver._parse):
                with self.assertRaises(sc.ContractError):fn(PAIR,z,b"bad")
                with self.assertRaises(sc.ContractError):fn(PAIR|{"month":"2025-01"},z,c)
    def test_acquire_drift_before_any_write(self):
        from test_real_dev_pipeline import TestPipeline,fixture as mock_fixture
        p=prod.source_plan()[0];z,c=mock_fixture(p)
        t=TestPipeline("test_full_pipeline")
        t.elig=(ROOT.parent/"eligibility_metadata.json").read_bytes()
        t.urls={p["url"]:z,p["url"]+".CHECKSUM":c}
        try:
            t.setUp()
            with self.assertRaisesRegex(sc.ContractError,"CP86 ZIP source drift"):
                t.run_candidate()
            self.assertEqual(t.calls,[p["url"]+".CHECKSUM",p["url"]])
            self.assertEqual(t.auth.claim.call_count,1)
            self.assertEqual(t.storage.objects,{})
        finally:t.doCleanups()
    def test_all_124_full_month_synthetic(self):
        # All 16 real anomaly timestamp pairs, artificial OHLCV, and artificial
        # positions of ordinary missing slots; counts mirror CP85 only.
        raw={};entryset={}
        for p in prod.source_plan():
            e=REAL[p["asset"],p["month"]];lo,hi=sc.bounds(p["month"])
            bad={r["open_time_us"]:r for r in e["quarantined_rows"]}
            missing=(hi-lo)//sc.HOUR-e["rows"];skip=set(t for t in reversed(range(lo,hi,sc.HOUR)) if t not in bad)
            skip=set(sorted(skip,reverse=True)[:missing])
            rows=[];q=[]
            for t in range(lo,hi,sc.HOUR):
                if t in skip:continue
                b=bad.get(t);r=fields(t//1000,b["source_close_time_us"]//1000 if b else None);rows.append(r)
                if b:q.append(provenance(len(rows),r,b["reason"]))
            z,c=fixture(p,rows);raw.update(zip(prod.names(p),(z,c)));entryset[(p["asset"],p["month"])]=entry(p,z,c,len(rows),q)
        with synthetic_registry(entryset):
            self.assertEqual(sum(e["rows"] for e in entryset.values()),90572)
            self.assertEqual(sum(e["valid_rows"] for e in entryset.values()),90556)
            eligibility=(ROOT.parent/"eligibility_metadata.json").read_bytes();run="a"*32
            prepared,m=prod.prepare_dataset(raw,eligibility,run_id=run)
            result=ver.verify_preparation(raw,prepared,eligibility,run_id=run)
            self.assertEqual(m["quarantined_archive_rows"],16);self.assertEqual(len(prepared),81)
            self.assertEqual(sum(x["raw_row_count"] for x in result["archive_records"]),90572)
            self.assertEqual(sum(x["row_count"] for x in result["archive_records"]),90556)
            self.assertEqual(result["status"],"INDEPENDENT_PREPARATION_VERIFIED_WITH_GAPS")
            self.assertFalse(m["authorization_for_formal_execution"])
            for cell in m["cells"]:
                prefix,end=cell["plan"]["prefix_start_us"],cell["plan"]["end_us"]
                timestamps={x["open_time_us"] for e in cell["provenance"] for x in e["quarantined_rows"] if prefix<=x["open_time_us"]<end}
                native=[json.loads(x) for x in gzip.decompress(prepared[cell["native"]["path"]]).splitlines()]
                self.assertFalse(timestamps & {x["open_time_us"] for x in native})
                for tf,step in (("4h",4*sc.HOUR),("1d",sc.DAY)):
                    artifacts=cell["derived"][tf];audit=[json.loads(x) for x in gzip.decompress(prepared[artifacts["audit"]["path"]]).splitlines()]
                    analytical=[json.loads(x) for x in gzip.decompress(prepared[artifacts["analytical"]["path"]]).splitlines()]
                    starts={x["open_time_us"] for x in analytical};by={x["open_time_us"]:x for x in audit}
                    for t in timestamps:
                        b=t//step*step;self.assertNotIn(b,starts);self.assertIn(t,by[b]["missing_native_open_times_us"])
            tampered=m|{"source_pin_registry_sha256":"0"*64}
            with self.assertRaisesRegex(sc.ContractError,"manifest reconstruction mismatch"):ver.verify_preparation(raw,prepared|{"prepared-manifest.json":sc.canonical(tampered)},eligibility,run_id=run)

if __name__=="__main__":unittest.main()
