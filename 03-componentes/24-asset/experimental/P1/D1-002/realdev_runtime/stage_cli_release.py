"""CP78 operational entry: owner-approved DEV preparation only.
Reuse CP77 admission and stages without changing the preserved candidates.
"""
import os,re,sys,time
from pathlib import Path
from source_contract import canonical,sha
from real_dev_contract import require
import real_dev_acquirer as a
import stage_cli as cli
import stage_cli_development as devcli
import production_ports as ports
import lifecycle_candidate as life

ROOT=Path(__file__).resolve().parent
def code_digest(root=ROOT,workflow=None):
    workflow=workflow if workflow is not None else root.parents[5]/life.WORKFLOW
    return sha(canonical({"candidate_digest":devcli.code_digest(root),
                         "release_entry":sha((root/"stage_cli_release.py").read_bytes()),
                         "deployed_workflow":sha(workflow.read_bytes())}))

def context(stage,env,digest):
    ctx=cli.identity(stage,env,digest)
    require(env.get("EXPECTED_RUNNER_SHA")==ctx.runner_sha and
            env.get("GITHUB_ACTOR")=="rogerio-raposo" and
            env.get("GITHUB_TRIGGERING_ACTOR")=="rogerio-raposo","approved dispatch owner/runner")
    return ctx

def main(stage,mode):
    # Invalid invocation cannot reach an operational port.
    require(mode in ("precheck","execute"),"entry mode")
    env=os.environ;ctx=context(stage,env,code_digest())
    def request(method,path,body):
        return ports.github_request(method,path,body,env["GH_TOKEN"])
    clock=lambda:int(time.time())
    if mode=="precheck":
        devcli.precheck(stage,env,ctx,request=request,clock=clock);return
    def write(k,v):
        require(re.fullmatch("[a-z_]+",k) and re.fullmatch("[A-Za-z0-9+/=]+",v),"output format")
        with open(env["GITHUB_OUTPUT"],"a") as f:f.write(k+"="+v+"\n")
    devcli.run_stage(stage,env,ctx,request=request,bind=ports.bind,write=write,clock=clock,mono=time.monotonic,
        eligibility=(ROOT/"eligibility_metadata.json").read_bytes())

if __name__=="__main__":
    try:main(sys.argv[1],sys.argv[2]);print("CP78_STAGE_PASS",sys.argv[1])
    except Exception as e:print("CP78_STAGE_DENIED",type(e).__name__);sys.exit(1)
