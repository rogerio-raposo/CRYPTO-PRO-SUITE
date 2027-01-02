"""CP176 isolated one-shot LOCAL DEV experiment. No connected/formal authority."""
import argparse,ctypes,hashlib,io,json,os,pathlib,platform,resource,signal,sqlite3,subprocess,sys,time,zipfile
from importlib import metadata

ROOT=pathlib.Path(__file__).resolve().parent.parent
BASE="abd1f75f778debc4d8cbea6ae1ceabdfe5ead89c"
EXPERIMENT="ASSET-P1-D1-EXPANDED-001"
MODE="LOCAL_DEV_EXPERIMENT_ONLY"
ARTIFACTS={"prepared":"cp173-private/Asset_PRO_CP173_DEV_Preparado.zip","adjudication":"cp174-private/Asset_PRO_CP174_Adjudicacao_Lacunas_DEV.zip"}
ROSTER="b7f439429054b20af8638abcb380a986070b658ce32bb85100464c4616c05214"
ADMISSION="d61f167eb6313b97a32fee9c34d16839a51ce9af896276d645c5665f68eacd6b"
CAP=256*1024**2
WALL=7200
MEM=6*1024**3
FIXTURE="runner/03-componentes/24-asset/experimental/P1/P1_D1_002_SYNTHETIC_FIXTURE_SPEC.json"
SPEC_PIN="3b7bc44595ebe098d18d4f6c2c66a4bfed68b71365bcb7dc572c065f000d7c49"
RUN="LOCAL-EXPANDED-001-CP176"
PRIVATE=ROOT/"cp176-private"
FREEZE=PRIVATE/"execution-freeze.json"
RUN_HOME=PRIVATE/RUN
ENC=json.JSONEncoder(sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)
def require(ok,msg):
    if not ok:raise ValueError(msg)
def canonical(o):return (ENC.encode(o)+"\n").encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def filehash(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()
def read_doc(p,pin=None):
    b=p.read_bytes();require(pin is None or sha(b)==pin,"document pin")
    d=json.loads(b);require(canonical(d)==b,"canonical document");return d,b
def exclusive(path,raw):
    with path.open("xb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
def digest_stream(obj):
    h=hashlib.sha256()
    for part in ENC.iterencode(obj):h.update(part.encode())
    h.update(b"\n");return h.hexdigest()
def bounded_write(path,obj,cap):
    size=0;h=hashlib.sha256()
    with path.open("xb") as f:
        for part in ENC.iterencode(obj):
            b=part.encode();size+=len(b);require(size+1<=cap,"output cap")
            h.update(b);f.write(b)
        f.write(b"\n");h.update(b"\n");size+=1;f.flush();os.fsync(f.fileno())
    return {"sha256":h.hexdigest(),"bytes":size}
def path_setup():
    roots=["cp176-code","cp175-code","cp174-code","expanded","runner/03-componentes/24-asset/experimental/P1/D1-002/engine","runner/legacy","runner/03-componentes/24-asset/experimental/P1/D1-002","runner/feed"]
    sys.path[:0]=[str(ROOT/r) for r in roots]
def source_inventory():
    roots=["cp176-code","cp175-code","cp174-code","expanded","runner"]
    return {str(p.relative_to(ROOT)):filehash(p) for n in roots for p in sorted((ROOT/n).rglob("*")) if p.is_file() and not p.is_symlink() and "__pycache__" not in p.parts and p.suffix in (".py",".json")}
def runtime_identity():
    deps={}
    for n in ("cryptography","cffi"):
        try:d=metadata.distribution(n)
        except metadata.PackageNotFoundError:
            deps[n]=None;continue
        files={}
        for f in d.files or ():
            p=pathlib.Path(d.locate_file(f))
            if p.is_file() and p.suffix in (".py",".so",".pyd") and "__pycache__" not in p.parts:files[str(f)]=filehash(p)
        deps[n]={"version":d.version,"files_sha256":sha(canonical(files)),"files":len(files)}
    return {"python":sys.version,"python_executable_sha256":filehash(pathlib.Path(sys.executable)),"platform":platform.platform(),"dependency_pins":deps,"workspace_sha256":sha(str(ROOT).encode())}
def freeze_body(grant_public,terminal_public):
    return dict(kind="LOCAL_DEV_EXECUTION_FREEZE_PROPOSAL",experiment=EXPERIMENT,mode=MODE,phase="DEV",run_id=RUN,attempt=1,route_owner_approved=True,actual_execution_authorized=False,formal_execution_authorized=False,candidate_lock=None,review_status="NOT_AUTHORIZED",base_commit=BASE,prepared_sha256=filehash(ROOT/ARTIFACTS["prepared"]),adjudication_archive_sha256=filehash(ROOT/ARTIFACTS["adjudication"]),admission_sha256=ADMISSION,input_roster_sha256=ROSTER,fixture_sha256=SPEC_PIN,code=source_inventory(),runtime=runtime_identity(),caps=dict(wall_seconds=WALL,address_space_bytes=MEM,canonical_output_bytes=CAP,max_attempts=1),grant_public=grant_public,terminal_public=terminal_public,authority="LOCAL_OPERATOR_ATTESTATION_NOT_OWNER_CRYPTOGRAPHIC_SIGNATURE_OR_CONNECTED_CONTROL")
def verify_freeze(pin):
    f,raw=read_doc(FREEZE,pin)
    require(f==freeze_body(f["grant_public"],f["terminal_public"]),"freeze contents/runtime/source drift")
    require(f["prepared_sha256"]=="e50e37db43dab9b3ad0b0d6fe4bbcee21bc7936f9d474a5df09911b8ad3214b2" and f["adjudication_archive_sha256"]=="f0499691f750b245ceede3c58b3bae694b85118ac5bc7d9559d12d56cc1bbd99" and filehash(ROOT/FIXTURE)==SPEC_PIN,"dataset/fixture pin")
    return f,raw
def grant_body(freeze_pin,approval_ref,issued,expires):
    require(approval_ref=="OWNER_EXPLICIT_EXECUTION_APPROVAL:"+freeze_pin,"explicit approval reference")
    require(type(issued)==type(expires)==int and 0<expires-issued<=900,"grant lifetime")
    return dict(kind="LOCAL_OPERATOR_ATTESTED_OWNER_EXECUTION_GRANT",experiment=EXPERIMENT,mode=MODE,phase="DEV",run_id=RUN,attempt=1,freeze_sha256=freeze_pin,approval_reference=approval_ref,issued_at=issued,expires_at=expires,experimental_execution_authorized=True,formal_execution_authorized=False)
def authenticate(raw,pin,body,public):
    path_setup()
    from dev_formal_flow_candidate import verify_signed_receipt
    verify_signed_receipt(raw,pin,body,public)
def check_grant(f,freeze_pin,grant_path,grant_pin,now):
    g,raw=read_doc(grant_path,grant_pin);b=g["body"]
    expected=grant_body(freeze_pin,b["approval_reference"],b["issued_at"],b["expires_at"])
    require(type(now)==int and b["issued_at"]<=now<b["expires_at"],"grant expired/not yet valid")
    authenticate(raw,grant_pin,expected,f["grant_public"])
    return raw
def restrict(wall=WALL,mem=MEM):
    # Hard virtual address-space cap is stricter than merely measuring RSS.
    resource.setrlimit(resource.RLIMIT_AS,(mem,mem))
    resource.setrlimit(resource.RLIMIT_CPU,(wall,wall))
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    signal.signal(signal.SIGALRM,lambda *_:os._exit(124))
    signal.alarm(wall)
def parent_guard(expected):
    require(type(expected)==int and expected>1 and os.getppid()==expected,"supervisor identity")
    # Linux parent-death signal: an interrupted supervisor cannot leave a live worker.
    libc=ctypes.CDLL(None,use_errno=True)
    require(libc.prctl(1,signal.SIGKILL,0,0,0)==0 and os.getppid()==expected,"parent-death guard")
def claim(run_home,grant_pin):
    path_setup()
    from dev_analytical_candidate import FixtureLedger
    run_home.mkdir(mode=0o700,parents=False,exist_ok=True)
    ledger=FixtureLedger(run_home/"claim.sqlite")
    ledger.claim(RUN,grant_pin)
    return ledger
def claimed(run_home,grant_pin):
    with sqlite3.connect(f"file:{run_home/'claim.sqlite'}?mode=ro",uri=True) as db:
        return db.execute("SELECT manifest,status,result FROM claims WHERE identity=?",(RUN,)).fetchone()==(grant_pin,"CLAIMED",None)
def fail(run_home):
    with sqlite3.connect(run_home/"claim.sqlite") as db:db.execute("UPDATE claims SET status='FAILED' WHERE identity=? AND status='CLAIMED'",(RUN,))
def worker_result(freeze_pin,grant_pin):
    # This is the only real analytical path; called only by claimed worker.
    path_setup()
    import admission_cp175 as a
    from expanded_executor_cp175 import _select
    from expanded_scope import EXPERIMENT as ALGORITHM_SCOPE
    from dev_selection_candidate import plain
    from synthetic_gate import read_spec
    cells,ctx=a.load(ROOT/ARTIFACTS["prepared"],ROOT/ARTIFACTS["adjudication"])
    require(sha(canonical(ctx))==ADMISSION and ctx["input_roster_sha256"]==ROSTER,"admission exact binding")
    with zipfile.ZipFile(io.BytesIO(a.read_pinned(ROOT/ARTIFACTS["adjudication"],a.ADJ_ARCHIVE))) as z:
        raw=z.read("adjudication.json");require(sha(raw)==a.ADJ_PIN,"adjudication pin")
        decl={(d["asset"],d["timeframe"],d["segment"]):d for d in json.loads(raw)["cells"]}
    def verify(k,s):return a.verify_cell(k,s,decl[k])
    selection,groups,evidence=_select(read_spec(ROOT/FIXTURE),cells,verify)
    # The shared algorithm uses its synthetic implementation-scope label.
    # Replace ONLY scope labels in selection/group results, without changing decisions.
    require(selection["scope"]==ALGORITHM_SCOPE and all(g["scope"]==ALGORITHM_SCOPE for g in groups.values()),"algorithm scope")
    selection=selection|{"scope":EXPERIMENT}
    groups={k:v|{"scope":EXPERIMENT} for k,v in groups.items()}
    return plain(dict(experiment=EXPERIMENT,mode=MODE,phase="DEV",run_id=RUN,attempt=1,freeze_sha256=freeze_pin,grant_sha256=grant_pin,fixture_spec_sha256=SPEC_PIN,admission=ctx,algorithm_scope=ALGORITHM_SCOPE,formal_execution_authorized=False,candidate_lock=None,review_status="NOT_AUTHORIZED",selection=selection,groups=groups,evidence=evidence))
def result_envelope(body):
    return body|{"result_sha256":digest_stream(body)}
def result_scope(doc,freeze_pin,grant_pin):
    require((doc["experiment"],doc["mode"],doc["phase"],doc["run_id"],doc["attempt"],doc["freeze_sha256"],doc["grant_sha256"],doc["fixture_spec_sha256"],doc["formal_execution_authorized"],doc["candidate_lock"],doc["review_status"])==(EXPERIMENT,MODE,"DEV",RUN,1,freeze_pin,grant_pin,SPEC_PIN,False,None,"NOT_AUTHORIZED"),"result identity")
    require(doc["admission"]["input_roster_sha256"]==ROSTER and sha(canonical(doc["admission"]))==ADMISSION,"admission pin")
    require(doc["result_sha256"]==digest_stream({k:v for k,v in doc.items() if k!="result_sha256"}),"result digest")
    expect={(x,y) for x in ("1d","4h") for y in ("M1","M2","M3")}
    groups=doc["groups"]["entries"];evidence=doc["evidence"]["entries"]
    require(len(groups)==len(evidence)==6 and {tuple(x[0]) for x in groups}=={tuple(x[0]) for x in evidence}==expect,"six group roster")
    require(doc["selection"]["scope"]==EXPERIMENT and all(v["scope"]==EXPERIMENT for _,v in groups),"selection scope")
    path_setup()
    from expanded_scope import EXPERIMENT as algorithm_scope
    from expanded_pipeline import compose_all
    from expanded_selection import CELLS,GRID,registry,edge_population,structural_neighbors
    from dev_selection_candidate import plain
    from p1_profiles import canonical_profile_id
    def key_tuple(x):
        return tuple(key_tuple(v) for v in x) if isinstance(x,list) else x
    def entries(obj):
        if obj=={}:return {}
        require(set(obj)=={"entries"},"tagged map")
        arr=obj["entries"];out={key_tuple(k):v for k,v in arr};require(len(out)==len(arr),"duplicate tagged key");return out
    gg={tuple(k):v for k,v in groups};ee={tuple(k):v for k,v in evidence}
    require(doc["algorithm_scope"]==algorithm_scope,"implementation scope")
    recomposed=plain(compose_all({k:v|{"scope":algorithm_scope} for k,v in gg.items()}))|{"scope":EXPERIMENT}
    require(recomposed==doc["selection"],"global composition")
    for (tf,method),v in ee.items():
        ds=registry(tf,method);dets=entries(v["detectors"]);edges=entries(v["detector_edges"])
        require(set(dets)==set(ds) and all(set(entries(x["cells"]))==set(CELLS) for x in dets.values()),"detector evidence roster")
        require(set(edges)==set(edge_population(tf,method,{})["edges"]) and all(set(entries(x))==set(CELLS) for x in edges.values()),"detector edge roster")
        stage=gg[tf,method]["detector_stage"]
        if stage["status"]=="DIAGNOSTIC_REPRESENTATIVES":
            ids={"|".join(k):k for k in ds};retained=[ids[k] for k in stage["selected"]]
            require(1<=len(retained)<=3 and len(set(retained))==len(retained),"retained coordinates")
            expected_profiles={canonical_profile_id(method,tf,ds[d],dict(zip(("q","b","m"),p))) for d in retained for p in GRID}
            expected_edges={(d,a,b) for d in retained for a,b in structural_neighbors()}
            require(set(v["profiles"])==expected_profiles and len(v["assessments"])==len(expected_profiles) and all(set(entries(x["cells"]))==set(CELLS) for x in v["profiles"].values()),"structural profile roster")
            for fld in ("structural_edges","edge_details"):
                e=entries(v[fld]);require(set(e)==expected_edges and all(set(entries(x))==set(CELLS) for x in e.values()),"structural edge roster")
        else:require(not ({"profiles","assessments","structural_edges","edge_details"}&set(v)),"unexpected structural evidence")
    return doc["result_sha256"]
def package_meta(path,freeze_pin,grant_pin,cap):
    require(0<path.stat().st_size<=cap,"bounded output")
    with path.open("rb") as f:doc=json.load(f)
    result_pin=result_scope(doc,freeze_pin,grant_pin)
    require(digest_stream(doc)==filehash(path),"exact canonical result")
    return dict(kind="LOCAL_DEV_RESULT_MANIFEST",experiment=EXPERIMENT,mode=MODE,phase="DEV",run_id=RUN,freeze_sha256=freeze_pin,grant_sha256=grant_pin,result_sha256=result_pin,result_file_sha256=filehash(path),result_bytes=path.stat().st_size,formal_execution_authorized=False,candidate_lock=None)
def sign_terminal(body,key_path,public):
    path_setup()
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    key=Ed25519PrivateKey.from_private_bytes(key_path.read_bytes())
    raw=canonical({"body":body,"signature":key.sign(canonical(body)).hex()})
    authenticate(raw,sha(raw),body,public);return raw
def worker(freeze_pin,grant_pin):
    restrict()
    f,fr=verify_freeze(freeze_pin)
    g=RUN_HOME/"grant.json";gr=check_grant(f,freeze_pin,g,grant_pin,int(time.time()))
    require(claimed(RUN_HOME,grant_pin),"no claim")
    exclusive(RUN_HOME/"worker-started",b"1\n")
    pending=RUN_HOME/"pending";pending.mkdir(mode=0o700)
    doc=result_envelope(worker_result(freeze_pin,grant_pin))
    bounded_write(pending/"result.json",doc,CAP-len(fr)-len(gr))
def reader(freeze_pin,grant_pin):
    restrict()
    verify_freeze(freeze_pin);require(claimed(RUN_HOME,grant_pin),"readback claim")
    p=RUN_HOME/"pending"
    m=package_meta(p/"result.json",freeze_pin,grant_pin,CAP)
    exclusive(p/"manifest.json",canonical(m))
def dispatch(freeze_pin,grant_path,grant_pin):
    start=time.monotonic();restrict();f,fr=verify_freeze(freeze_pin)
    gr=check_grant(f,freeze_pin,grant_path,grant_pin,int(time.time()))
    require(not RUN_HOME.exists(),"run namespace already used")
    # Confirm terminal signing capability before consuming the single attempt.
    sign_terminal({"kind":"LOCAL_TERMINAL_KEY_PREFLIGHT","freeze_sha256":freeze_pin},PRIVATE/"terminal.key",f["terminal_public"])
    ledger=claim(RUN_HOME,grant_pin)
    try:
        exclusive(RUN_HOME/"grant.json",gr)
        for step in ("worker","reader"):
            remaining=WALL-(time.monotonic()-start);require(remaining>0,"wall limit")
            subprocess.run([sys.executable,"-I","-B",__file__,step,freeze_pin,grant_pin,"--parent-pid",str(os.getpid())],check=True,timeout=remaining,stdin=subprocess.DEVNULL)
        pending=RUN_HOME/"pending"
        m,mraw=read_doc(pending/"manifest.json")
        require(m["result_file_sha256"]==filehash(pending/"result.json") and m["result_bytes"]==(pending/"result.json").stat().st_size,"readback changed")
        terminal=dict(kind="LOCAL_DEV_TERMINAL_ATTESTATION",experiment=EXPERIMENT,mode=MODE,phase="DEV",run_id=RUN,freeze_sha256=freeze_pin,grant_sha256=grant_pin,manifest_sha256=sha(mraw),result_sha256=m["result_sha256"],status="COMPLETE_EXPERIMENTAL_EVIDENCE_ONLY",formal_execution_authorized=False,candidate_lock=None)
        tr=sign_terminal(terminal,PRIVATE/"terminal.key",f["terminal_public"])
        require(len(fr)+len(gr)+len(mraw)+len(tr)+m["result_bytes"]<=CAP,"complete package cap")
        require(time.monotonic()-start<WALL,"wall limit")
        exclusive(pending/"freeze.json",fr);exclusive(pending/"grant.json",gr);exclusive(pending/"terminal.json",tr)
        ledger.finish(RUN,m["result_sha256"])
        pending.rename(RUN_HOME/"complete")
        print("LOCAL_DEV_COMPLETE",m["result_sha256"],sha(tr),flush=True)
    except BaseException:
        fail(RUN_HOME);raise
def main():
    p=argparse.ArgumentParser();p.add_argument("action",choices=("preflight","dispatch","worker","reader"));p.add_argument("freeze_pin");p.add_argument("grant_pin",nargs="?");p.add_argument("--grant",type=pathlib.Path);p.add_argument("--parent-pid",type=int);a=p.parse_args()
    if a.action=="preflight":
        verify_freeze(a.freeze_pin);require(not RUN_HOME.exists(),"already used");print("FREEZE_PREFLIGHT_PASS; NO GRANT OR REPLAY")
    elif a.action=="dispatch":
        require(a.grant is not None and a.grant_pin is not None,"signed grant required");dispatch(a.freeze_pin,a.grant,a.grant_pin)
    elif a.action=="worker":
        parent_guard(a.parent_pid);worker(a.freeze_pin,a.grant_pin)
    else:
        parent_guard(a.parent_pid);reader(a.freeze_pin,a.grant_pin)
if __name__=="__main__":main()
