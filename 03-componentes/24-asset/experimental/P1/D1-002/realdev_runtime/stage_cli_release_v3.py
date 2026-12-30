"""CP83 third owner-approved DEV prep. Explicit CP82 overlay; no old scope replay."""
import os,re,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent
OVERLAY=ROOT/"cp82_quarantine"
# Resolve all producer/verifier imports from the approved overlay before any
# application dependency is imported; original immutable modules remain intact.
sys.path.insert(0,str(OVERLAY))
from source_contract import canonical,sha,ContractError
from real_dev_contract import require
import source_contract,real_dev_contract,real_dev_verifier
import real_dev_acquirer as a
import real_dev_runtime as runtime
import stage_cli_release as previous
import stage_cli_release_v2 as release2
import stage_cli_development as devcli
import production_ports as ports
import lifecycle_candidate as life
import real_dev_transport_v2 as transport
from diagnostic_codes_v2 import RequestProgress,safe_code

EPOCH="REAL-DEV-20261230-03"
RUN="e08751e0f78949a5a9c7e7d3efca3156"
ANCHOR="experiment/asset-p1-d1-002-realdev-anchor-03"
PRIOR_SEEDS=("bd33025b4fe291b03bd9ea39cedc41e4a0774d98","d12ce4df3db4ae451720863ab65556505da969e9","0"*40)
OVERLAY_FILES=("source_contract.py","real_dev_contract.py","real_dev_verifier.py","test_cp82_quarantine.py","CP82_SHA256SUMS")

def assert_overlay():
    for m in (source_contract,real_dev_contract,real_dev_verifier):
        require(Path(m.__file__).resolve().parent==OVERLAY,"quarantine overlay origin")
    require(a.verify_archive is real_dev_contract.verify_archive and a.prepare_dataset is real_dev_contract.prepare_dataset and
            runtime.verify_preparation is real_dev_verifier.verify_preparation,"quarantine runtime bindings")

def code_digest(root=ROOT,workflow=None):
    workflow=workflow if workflow is not None else root.parents[5]/life.WORKFLOW
    return sha(canonical({"previous":release2.code_digest(root,workflow),
        "quarantine_overlay":{f:sha((root/"cp82_quarantine"/f).read_bytes()) for f in OVERLAY_FILES},
        "entry":sha((root/"stage_cli_release_v3.py").read_bytes()),"workflow":sha(workflow.read_bytes())}))

def scope3(s,code_sha):
    a.check_scope(s,code_sha)
    require(s["epoch_id"]==EPOCH and s["run_id"]==RUN and s["seed_git_sha"] not in PRIOR_SEEDS,"CP83 exact fresh scope")
    return s

def anchor_request(request):
    oldr=ports.ROOT+"/git/ref/heads/"+life.BRANCH
    oldw=ports.ROOT+"/git/refs/heads/"+life.BRANCH
    def route(method,path,body):
        if path==oldr:
            require(method=="GET" and body is None,"anchor read")
            return request(method,ports.ROOT+"/git/ref/heads/"+ANCHOR,None)
        if path==oldw:
            require(method=="PATCH" and type(body) is dict and set(body)=={"sha","force"} and
                    a.hx(body["sha"],40) and body["force"] is False,"anchor non-force CAS")
            return request(method,ports.ROOT+"/git/refs/heads/"+ANCHOR,body)
        require(not path.startswith(ports.ROOT+"/git/ref/") and not path.startswith(ports.ROOT+"/git/refs/"),"unexpected anchor ref")
        return request(method,path,body)
    return route

class SafeProgress(RequestProgress):
    def __call__(self,url,cap,*,deadline):
        body=super().__call__(url,cap,deadline=deadline)
        i,kind=self.last
        if kind=="ZIP" and (i%16==0 or i==124):print("CP83_ZIP_RECEIVED",i,flush=True)
        return body

def run(stage,mode,env,ctx,*,request,clock,mono,write,eligibility,progress):
    assert_overlay()
    require(mode in ("precheck","execute"),"entry mode")
    if mode=="precheck":require(not any(k.startswith("REALDEV_") for k in env),"precheck must have no operational credentials")
    s,_,_,_=devcli.admission(stage,env,ctx,request=request,clock=clock)
    scope3(s,ctx.code_sha)
    if mode=="precheck":return
    def bind(name):
        p=ports.bind(name,request=anchor_request(request))
        if name=="execute":
            require(set(p)=={"api","pg","aws","transport"},"executor ports")
            p=p|{"transport":SafeProgress(transport.bounded_get_candidate)}
            progress.append(p["transport"])
        else:require("transport" not in p,"unexpected transport")
        return p
    devcli.run_stage(stage,env,ctx,request=request,bind=bind,write=write,clock=clock,mono=mono,eligibility=eligibility)

def main(stage,mode,progress):
    require(mode in ("precheck","execute"),"entry mode")
    env=os.environ;ctx=previous.context(stage,env,code_digest())
    def request(method,path,body):return ports.github_request(method,path,body,env["GH_TOKEN"])
    def write(k,v):
        require(re.fullmatch("[a-z_]+",k) and re.fullmatch("[A-Za-z0-9+/=]+",v),"output format")
        with open(env["GITHUB_OUTPUT"],"a") as f:f.write(k+"="+v+"\n")
    run(stage,mode,env,ctx,request=request,clock=lambda:int(time.time()),mono=time.monotonic,write=write,
        eligibility=(ROOT/"eligibility_metadata.json").read_bytes(),progress=progress)

def diagnostic(exc,progress):
    return progress[-1].event(exc) if progress else {"code":safe_code(exc),"last_attempted_pair":0,"last_attempted_kind":"NONE"}

if __name__=="__main__":
    progress=[]
    try:main(sys.argv[1],sys.argv[2],progress);print("CP83_STAGE_PASS",sys.argv[1],sys.argv[2],flush=True)
    except Exception as exc:print("CP83_STAGE_DENIED",canonical(diagnostic(exc,progress)).decode().strip(),flush=True);sys.exit(1)
