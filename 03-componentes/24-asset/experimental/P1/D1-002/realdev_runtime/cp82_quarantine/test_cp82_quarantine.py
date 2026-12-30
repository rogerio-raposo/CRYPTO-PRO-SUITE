"""Synthetic-only CP82 tests; exact timestamp anomaly, artificial price/volume."""
import csv,gzip,io,json,unittest,zipfile
from pathlib import Path
from source_contract import bounds,HOUR,DAY,canonical,sha,ContractError,parse_archive
import real_dev_contract as producer
import real_dev_verifier as verifier
from real_dev_runtime import metadata

PAIR=producer.source_plan()[2]; START,END=bounds(PAIR["month"])
BAD_OPEN=1608559200000; BAD_CLOSE=1608558440521; T=BAD_OPEN*1000

def fields(a,b=None):
    return [str(a),"100","102","99","101","1",str(a+3599999 if b is None else b),"120","2","0","0","0"]
def fixture(pair,rows):
    z,_=producer.names(pair);stream=io.StringIO(newline="")
    csv.writer(stream,lineterminator="\n").writerows(rows)
    out=io.BytesIO()
    with zipfile.ZipFile(out,"w") as zipf:zipf.writestr(z[:-4]+".csv",stream.getvalue())
    raw=out.getvalue();return raw,(sha(raw)+"  "+z+"\n").encode()
def sample():
    # Four deliberately synthetic missing slots after the observed anomaly.
    return [fields(t//1000,BAD_CLOSE if t==T else None) for t in range(START,END-4*HOUR,HOUR)]
class Quarantine(unittest.TestCase):
    def compare(self,rows):
        raw,check=fixture(PAIR,rows)
        p,pm=producer.verify_archive(PAIR,raw,check)
        v,vm=verifier._parse(PAIR,raw,check)
        self.assertEqual((p,pm),(v,vm));return p,pm
    def test_observed_timestamp_fixture(self):
        rows=sample();p,m=self.compare(rows)
        self.assertEqual((len(rows),len(p),m["raw_row_count"],m["row_count"],m["quarantined_row_count"]),(740,739,740,739,1))
        self.assertNotIn(T,[x["open_time_us"] for x in p])
        self.assertEqual(m["quarantined_rows"],[dict(source_row_number=495,open_time_us=T,source_close_time_us=BAD_CLOSE*1000,
            reason="SOURCE_CLOSE_BEFORE_OPEN",source_row_sha256=sha(canonical(rows[494])))])
    def test_clean_archive(self):
        p,m=self.compare([fields(START//1000)])
        self.assertEqual((len(p),m["raw_row_count"],m["quarantined_rows"]),(1,1,[]))
    def test_default_strict_and_phase_scope(self):
        raw,check=fixture(PAIR,sample())
        with self.assertRaises(ContractError):parse_archive(PAIR["asset"],PAIR["month"],raw,check)
        fake=PAIR|{"month":"2025-01"}
        for fn in (producer.verify_archive,verifier._parse):
            with self.assertRaises(ContractError):fn(fake,raw,check)
    def reject(self,rows):
        raw,check=fixture(PAIR,rows)
        for fn in (producer.verify_archive,verifier._parse):
            with self.subTest(fn=fn.__name__),self.assertRaises(ContractError):fn(PAIR,raw,check)
    def test_reject_other_close_anomalies(self):
        for b in (BAD_OPEN,BAD_OPEN+3599998,BAD_OPEN+3600000,BAD_OPEN*1000-1,START//1000-1,1):
            self.reject([fields(START//1000),fields(BAD_OPEN,b)])
    def test_reject_bad_order_even_after_quarantine(self):
        self.reject([fields(START//1000),fields(BAD_OPEN,BAD_CLOSE),fields(BAD_OPEN)])
        self.reject([fields(START//1000),fields(BAD_OPEN,BAD_CLOSE),fields(BAD_OPEN-3600000)])
    def test_reject_wrong_open_scope_or_alignment(self):
        self.reject([fields(START//1000),fields(BAD_OPEN+1,BAD_CLOSE)])
        self.reject([fields(START//1000),fields(END//1000,BAD_CLOSE)])
    def test_reject_corrupt_ohlc_and_entirely_quarantined(self):
        row=fields(BAD_OPEN,BAD_CLOSE);row[2]="1"
        self.reject([fields(START//1000),row])
        self.reject([fields(BAD_OPEN,BAD_CLOSE)])
    def test_reject_checksum_and_bad_columns(self):
        raw,check=fixture(PAIR,sample())
        for fn in (producer.verify_archive,verifier._parse):
            with self.assertRaises(ContractError):fn(PAIR,raw+b"!",check)
        self.reject([fields(START//1000),fields(BAD_OPEN,BAD_CLOSE)[:-1]])
    def test_full_preparation_and_manifest_reconstruction(self):
        source={}
        for pair in producer.source_plan():
            rows=sample() if pair==PAIR else [fields(bounds(pair["month"])[0]//1000)]
            source.update(zip(producer.names(pair),fixture(pair,rows)))
        eligibility=Path("../eligibility_metadata.json").read_bytes();run="a"*32
        prepared,manifest=producer.prepare_dataset(source,eligibility,run_id=run)
        v=verifier.verify_preparation(source,prepared,eligibility,run_id=run)
        self.assertEqual(manifest["quarantined_archive_rows"],1)
        self.assertEqual(v["status"],"INDEPENDENT_PREPARATION_VERIFIED_WITH_GAPS")
        self.assertEqual(len(prepared),81);self.assertFalse(manifest["authorization_for_formal_execution"])
        key="BTCUSDT-2021H1";native=[json.loads(x) for x in gzip.decompress(prepared[key+"-native.jsonl.gz"]).splitlines()]
        self.assertNotIn(T,[x["open_time_us"] for x in native])
        for tf,step in (("4h",4*HOUR),("1d",DAY)):
            bucket=T//step*step
            audit=[json.loads(x) for x in gzip.decompress(prepared[f"{key}-{tf}-audit.jsonl.gz"]).splitlines()]
            analytical=[json.loads(x) for x in gzip.decompress(prepared[f"{key}-{tf}-analytical.jsonl.gz"]).splitlines()]
            target=next(x for x in audit if x["open_time_us"]==bucket)
            self.assertFalse(target["complete"]);self.assertIn(T,target["missing_native_open_times_us"])
            self.assertNotIn(bucket,[x["open_time_us"] for x in analytical])
            before=next(x for x in analytical if x["open_time_us"]==bucket-step)
            after=next(x for x in analytical if x["open_time_us"]==bucket+step)
            self.assertNotEqual(before["analysis_island_id"],after["analysis_island_id"])
        row=next(x for x in v["archive_records"] if (x["asset"],x["month"])==(PAIR["asset"],PAIR["month"]))
        self.assertEqual(row["quarantined_row_count"],1)
        meta=metadata({"run_id":run},v|{"claim_head":"0"*64})
        sqlrow=next(x for x in meta["archive"] if (x["asset"],x["month"])==(PAIR["asset"],PAIR["month"]))
        self.assertEqual(sqlrow["row_count"],739)
        self.assertEqual(sqlrow["zip_sha"],sha(source[producer.names(PAIR)[0]]))
        edited=json.loads(prepared["prepared-manifest.json"]);edited["quarantined_archive_rows"]=0
        with self.assertRaises(ContractError):verifier.verify_preparation(source,prepared|{"prepared-manifest.json":canonical(edited)},eligibility,run_id=run)
if __name__=="__main__":unittest.main()
