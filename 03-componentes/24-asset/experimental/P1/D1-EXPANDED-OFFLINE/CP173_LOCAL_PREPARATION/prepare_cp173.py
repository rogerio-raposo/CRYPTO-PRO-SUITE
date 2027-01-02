"""Private local CP173 preparation, exact captured input only. No network."""
import pathlib,zipfile,json,sys,stat
import expanded_real_preparation_cp173 as rp
RAW_PIN="7f3c172b515261d4641370b9517e1a5d5c7fd38f393bacd06d14234e9cb518ec"
CAPTURE_RUN="c1720000000000000000000000000003"
PREP_RUN="c1730000000000000000000000000004"
def read_raw(p):
    p=pathlib.Path(p);assert rp.sha(p.read_bytes())==RAW_PIN
    names={n for r in rp.source_plan() for n in rp.names(r)}
    assert len(names)==264
    with zipfile.ZipFile(p) as z:
        infos=z.infolist();files=[i.filename for i in infos if not i.is_dir()]
        assert len(files)==len(set(files)) and set(files)=={"capture-receipt.json"}|{"raw/"+n for n in names}
        assert all(i.filename=="raw/" for i in infos if i.is_dir())
        assert all(not stat.S_ISLNK(i.external_attr>>16) and not i.flag_bits&1 for i in infos)
        ri=z.getinfo("capture-receipt.json");assert 0<ri.file_size<=2*1024*1024
        receipt=json.loads(z.read(ri))
        assert rp.sha(rp.canonical(receipt))=="792d75253930d8eb85a71f72e5302c4735f722733bc4e805d7a44484d109cd74"
        assert receipt["run_id"]==CAPTURE_RUN and receipt["raw_count"]==264 and receipt["pairs_captured"]==132
        assert receipt["status"]=="FULL_RAW_RECEIVED_UNVALIDATED" and receipt["formal_execution_authorized"] is False
        assert receipt["plan_sha256"]==rp.sha(rp.canonical(rp.source_plan()))
        total=0;d={}
        for name in sorted(names):
            i=z.getinfo("raw/"+name);assert 0<i.file_size<=(rp.CHECKSUM_LIMIT if name.endswith(".CHECKSUM") else rp.ZIP_LIMIT)
            total+=i.file_size;assert total<=rp.RAW_CAP
            b=z.read(i);assert receipt["inventory"]["raw/"+name]=={"sha256":rp.sha(b),"size":len(b)}
            d[name]=b
        assert total==receipt["raw_bytes"]==4970854
    return d,receipt
def metadata(path):
    p=pathlib.Path(path)
    return tuple((p/n).read_bytes() for n in ("original.json","cp142.json","cp164.json"))
def main():
    raw,receipt=read_raw(sys.argv[1]);meta=metadata(sys.argv[2]);out=pathlib.Path(sys.argv[3])
    files,m=rp.prepare_supplied(raw,meta,run_id=PREP_RUN)
    assert len(files)==122 and len(m["cells"])==24
    assert sum(x["raw_row_count"] for x in m["archives"])==96060
    assert sum(x["row_count"] for x in m["archives"])==96027
    assert sum(x["quarantined_row_count"] for x in m["archives"])==33
    assert m["status"]=="GAPS_REQUIRE_ADJUDICATION" and not m["formal_execution_authorized"]
    receipt={"status":"PREPARED_PENDING_INDEPENDENT_VERIFICATION","experiment":rp.FORMAL_CANDIDATE,
             "phase":"DEV","run_id":PREP_RUN,"capture_run_id":CAPTURE_RUN,"raw_artifact_sha256":RAW_PIN,
             "capture_receipt_sha256":"792d75253930d8eb85a71f72e5302c4735f722733bc4e805d7a44484d109cd74",
             "manifest_sha256":rp.sha(files["manifest.json"]),"approval":"CP172 owner-approved single pinned SOURCE_LATE_CLOSE",
             "late_close_pin":rp.LATE_CLOSE_PIN,"raw_count":264,"prepared_count":122,"raw_bytes":sum(map(len,raw.values())),
             "prepared_bytes":sum(map(len,files.values())),"formal_execution_authorized":False,
             "inventory":{"prepared/"+n:{"sha256":rp.sha(v),"size":len(v)} for n,v in sorted(files.items())}}
    with zipfile.ZipFile(out,"x",compression=zipfile.ZIP_STORED) as z:
        for n,v in sorted(files.items()):z.writestr("prepared/"+n,v)
        z.writestr("preparation-receipt.json",rp.canonical(receipt))
    print(json.dumps({k:v for k,v in receipt.items() if k not in ("late_close_pin","inventory")},sort_keys=True))
    print("Artifact bytes",out.stat().st_size,"SHA256",rp.sha(out.read_bytes()))
if __name__=="__main__":main()
