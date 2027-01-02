"""Post-run read-only diagnostic of fully committed CP176 output; no detector replay."""
import collections,json,pathlib,sqlite3,sys,zipfile
ROOT=pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/"cp176-code"))
import local_dev_cp176 as m
PIN="3dbd44bf68ffad1acf12c6919907496e12bfeb6f2e56e0886d406c7c437548eb"
BASELINE_RESULT="24393166bf7efd846fe423d16a63305fbf2d67166658388becfa174e01866735"
BASELINE_PACKAGE="a27350579f7073e7e1a90fa0c761e54a72eb430d6fb9cb0f35793461f0622764"
def read_entries(obj):
    return obj.get("entries",[])
def support_summary(cells,metric):
    values=[(tuple(k),v[metric]) for k,v in cells]
    out={}
    for label,pred in (("all",lambda k:True),("original_assets",lambda k:k[0] in {"BTCUSDT","ETHUSDT","SOLUSDT","XRPUSDT"}),("added_assets",lambda k:k[0] not in {"BTCUSDT","ETHUSDT","SOLUSDT","XRPUSDT"}),("C1",lambda k:k[1]=="C1"),("C2",lambda k:k[1]=="C2")):
        a=[(k,v) for k,v in values if pred(k)];valid=[k for k,v in a if v["support"]=="VALID"]
        out[label]={"cells":len(a),"support":dict(collections.Counter(v["support"] for _,v in a)),"valid_assets":len({k[0] for k in valid}),"valid_cells":len(valid)}
    return out
def diagnostic(doc):
    gs={tuple(k):v for k,v in read_entries(doc["groups"])}
    evidence={tuple(k):v for k,v in read_entries(doc["evidence"])}
    summaries=[]
    for k,g in sorted(gs.items()):
        e=evidence[k];d=g["detector_stage"];s=g.get("structural_stage",{})
        detectors=[]
        for coord,x in read_entries(e["detectors"]):
            cells=read_entries(x["cells"]);ds=support_summary(cells,"SwingDensity");delay=support_summary(cells,"ConfirmationDelayMedian")
            detectors.append(dict(coordinate=coord,synthetic_gate=x["synthetic"]["gate"],integrity=x["integrity"],density=ds,delay=delay,aggregate_delay_supported=delay["all"]["valid_cells"]>=8 and delay["all"]["valid_assets"]>=3,aggregate_density_supported=ds["all"]["valid_cells"]>=8 and ds["all"]["valid_assets"]>=3))
        assessment=collections.Counter(x["status"] for x in e.get("assessments",[]))
        profiles=[]
        for name,v in sorted(e.get("profiles",{}).items()):
            cells=read_entries(v["cells"]);indet=[]
            for cell,meas in cells:
                bar=meas["counts"]["scored_bars"]
                if bar==meas["regimes"]["INDETERMINATE"]:indet.append(cell)
            profiles.append(dict(profile=name,status=v["status"],fully_indeterminate_cells=indet,hard_blocker_cells=[cell for cell,meas in cells if meas["hard_blocker"]]))
        edge_status={}
        for edge,metrics in read_entries(s.get("edge_support",{})):
            for i,metric in enumerate(metrics):
                name=("churn","event","protected_swing")[i]
                edge_status.setdefault(name,collections.Counter())[metric["status"]]+=1
        survivors=[x for x in detectors if x["synthetic_gate"]=="PASS" and x["integrity"]=="PASS"]
        summaries.append(dict(timeframe=k[0],method=k[1],group_status=g["status"],group_reason=g.get("reason"),detector_status=d["status"],detector_reason=d.get("reason"),detector_unresolved_count=len(d.get("unresolved",[])),detector_count=len(detectors),synthetic_pass=len(survivors),delay_supported_among_synthetic_pass=sum(x["aggregate_delay_supported"] for x in survivors),density_supported_among_synthetic_pass=sum(x["aggregate_density_supported"] for x in survivors),retained_detectors=len(d.get("selected",[])),structural_status=s.get("status"),structural_reason=s.get("reason"),structural_components=s.get("components",[]),structural_assessments=dict(assessment),structural_profiles_fully_indeterminate=sum(bool(x["fully_indeterminate_cells"]) for x in profiles),structural_profiles_with_hard_blocker=sum(bool(x["hard_blocker_cells"]) for x in profiles),structural_edge_support={n:dict(c) for n,c in edge_status.items()},group_candidate_count=len(g["candidates"]),detector_diagnostics=detectors,profile_diagnostics=profiles))
    return dict(kind="POST_RUN_DESCRIPTIVE_DIAGNOSTIC_ONLY",experiment=doc["experiment"],run_id=doc["run_id"],result_sha256=doc["result_sha256"],formal_execution_authorized=False,candidate_lock=None,global_selection=doc["selection"],baseline=dict(formal_experiment="ASSET-P1-D1-002",status="INCONCLUSIVE",result_sha256=BASELINE_RESULT,package_sha256=BASELINE_PACKAGE,assets=4,cells_per_timeframe=16,blocks=4,expected_scored_asset_days=2916),expanded_design=dict(assets=12,cells_per_timeframe=24,blocks=2,expected_scored_asset_days=2916),comparison_limitation="Different asset mix, calendars and island structure; same expected aggregate asset-days, not causal controlled comparison between cell counts; no scientific validation or formal lock.",groups=summaries)
def main():
    run=m.RUN_HOME;complete=run/"complete"
    m.require(complete.is_dir() and not (run/"pending").exists(),"no committed result")
    f,fr=m.read_doc(complete/"freeze.json",PIN)
    grant,gr=m.read_doc(complete/"grant.json")
    gp=m.sha(gr);b=grant["body"];expected=m.grant_body(PIN,b["approval_reference"],b["issued_at"],b["expires_at"]);m.authenticate(gr,gp,expected,f["grant_public"])
    meta,mraw=m.read_doc(complete/"manifest.json")
    t,tr=m.read_doc(complete/"terminal.json")
    expected_t=dict(kind="LOCAL_DEV_TERMINAL_ATTESTATION",experiment=m.EXPERIMENT,mode=m.MODE,phase="DEV",run_id=m.RUN,freeze_sha256=PIN,grant_sha256=gp,manifest_sha256=m.sha(mraw),result_sha256=meta["result_sha256"],status="COMPLETE_EXPERIMENTAL_EVIDENCE_ONLY",formal_execution_authorized=False,candidate_lock=None)
    m.authenticate(tr,m.sha(tr),expected_t,f["terminal_public"])
    m.require(set(x.name for x in complete.iterdir())=={"freeze.json","grant.json","manifest.json","terminal.json","result.json"},"output roster")
    m.require(sum(x.stat().st_size for x in complete.iterdir())<=m.CAP,"complete cap")
    with sqlite3.connect(f"file:{run/'claim.sqlite'}?mode=ro",uri=True) as db:
        row=db.execute("SELECT manifest,status,result FROM claims WHERE identity=?",(m.RUN,)).fetchone()
    m.require(row==(gp,"COMPLETE",meta["result_sha256"]),"complete ledger")
    p=complete/"result.json"
    m.require(m.filehash(p)==meta["result_file_sha256"] and p.stat().st_size==meta["result_bytes"],"result file integrity")
    # CP176 reader has already validated full rosters and semantic composition.
    # Recompute the result digest and scope in another read-only process now.
    with p.open("rb") as fp:doc=json.load(fp)
    m.require(m.result_scope(doc,PIN,gp)==meta["result_sha256"],"full result scope")
    m.require(m.digest_stream(doc)==meta["result_file_sha256"],"canonical result")
    d=diagnostic(doc);d["terminal_sha256"]=m.sha(tr);d["manifest_sha256"]=m.sha(mraw);d["grant_sha256"]=gp
    d["canonical_package_bytes"]=sum(x.stat().st_size for x in complete.iterdir())
    out=ROOT/"cp177-private/diagnostic.json";m.exclusive(out,m.canonical(d))
    print(json.dumps({k:v for k,v in d.items() if k!="groups"},indent=2))
    print(json.dumps([{k:v for k,v in g.items() if k not in ("detector_diagnostics","profile_diagnostics")} for g in d["groups"]],indent=2))
if __name__=="__main__":main()
