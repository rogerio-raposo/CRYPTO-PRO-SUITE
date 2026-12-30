"""CP80 owner-approved second DEV preparation; preserves CP78 and CP79."""
import os,re,sys,time
from pathlib import Path
from source_contract import canonical,sha
from real_dev_contract import require
import stage_cli_release as previous
import stage_cli_development as devcli
import production_ports as ports
import lifecycle_candidate as life
import retry_candidate_v2 as retry
from diagnostic_codes_v2 import safe_code

ROOT=Path(__file__).resolve().parent
def code_digest(root=ROOT,workflow=None):
    workflow=workflow if workflow is not None else root.parents[5]/life.WORKFLOW
    return sha(canonical({"cp78_components":previous.code_digest(root,workflow),
        "retry_candidate":retry.candidate_digest(root),"release_v2_entry":sha((root/"stage_cli_release_v2.py").read_bytes()),
        "deployed_workflow":sha(workflow.read_bytes())}))

def run(stage,mode,env,ctx,*,request,clock,mono,write,eligibility,progress):
    require(mode in ("precheck","execute"),"entry mode")
    if mode=="precheck":
        require(not any(k.startswith("REALDEV_") for k in env),"precheck must have no operational credentials")
    scope,_,_,_=devcli.admission(stage,env,ctx,request=request,clock=clock)
    retry.new_scope(scope,ctx.code_sha)
    if mode=="precheck":return
    def bind(name):
        p=retry.candidate_bind(name,scope=scope,code_sha=ctx.code_sha,request=request)
        if name=="execute":progress.append(p["transport"])
        return p
    # Re-admission inside the existing routine reuses the exact immutable pin.
    devcli.run_stage(stage,env,ctx,request=request,bind=bind,write=write,clock=clock,mono=mono,eligibility=eligibility)

def main(stage,mode,progress):
    require(mode in ("precheck","execute"),"entry mode")
    env=os.environ;ctx=previous.context(stage,env,code_digest())
    def request(method,path,body):
        return ports.github_request(method,path,body,env["GH_TOKEN"])
    def write(k,v):
        require(re.fullmatch("[a-z_]+",k) and re.fullmatch("[A-Za-z0-9+/=]+",v),"output format")
        with open(env["GITHUB_OUTPUT"],"a") as f:f.write(k+"="+v+"\n")
    run(stage,mode,env,ctx,request=request,clock=lambda:int(time.time()),mono=time.monotonic,
        write=write,eligibility=(ROOT/"eligibility_metadata.json").read_bytes(),progress=progress)

def diagnostic(exc,progress):
    return progress[-1].event(exc) if progress else {"code":safe_code(exc),"last_attempted_pair":0,"last_attempted_kind":"NONE"}

if __name__=="__main__":
    progress=[]
    try:
        main(sys.argv[1],sys.argv[2],progress)
        print("CP80_STAGE_PASS",sys.argv[1],sys.argv[2],flush=True)
    except Exception as exc:
        print("CP80_STAGE_DENIED",canonical(diagnostic(exc,progress)).decode().strip(),flush=True)
        sys.exit(1)
