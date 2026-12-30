"""Inactive CP77 entry point: same seven production stages, one approval record.
No network or operational credentials at import; real entry remains hard disabled.
CP71 source/CLI and CP76 activation are preserved as pinned dependencies.
"""
import base64,os,re,sys,time
from pathlib import Path
from source_contract import canonical,sha
from real_dev_contract import require
import real_dev_acquirer as a
import runtime_bridge as bridge
import production_stages as ps
import production_ports as ports
import activation_contract as ac
import development_activation as dev
import stage_cli as cli
import lifecycle_candidate as life

ROOT=Path(__file__).resolve().parent
LIVE_ENABLED=False
FILES=("development_activation.py","stage_cli_development.py","production_workflow_v3.yml")

def code_digest(root=ROOT):
    return sha(canonical({"cp71_digest":bridge.code_digest(root),
                         "development":{f:sha((root/f).read_bytes()) for f in FILES}}))

def readers(request):
    def record(commit,path):
        require(a.hx(commit,40) and commit!="0"*40 and path==dev.PATH,"approval read route")
        r=request("GET",ports.ROOT+"/contents/"+dev.PATH+"?ref="+commit,None)
        require(type(r) is dict and r.get("type")=="file" and r.get("path")==path and
                r.get("encoding")=="base64" and type(r.get("size")) is int and
                0<r["size"]<=16384 and type(r.get("content")) is str and
                len(r["content"])<=24000,"approval response")
        raw=base64.b64decode("".join(r["content"].splitlines()),validate=True)
        require(len(raw)==r["size"],"approval length")
        return raw
    def run(ctx):
        require(type(ctx) is ps.RunContext,"run metadata context")
        return request("GET",ports.ROOT+"/actions/runs/"+str(ctx.github_run_id),None)
    return record,run

def admission(stage,env,ctx,*,request,clock):
    require(stage in cli.JOBS,"stage")
    pin=ac.Pin(env.get("APPROVAL_COMMIT"),env.get("APPROVAL_SHA"))
    reader,run_reader=readers(request)
    scope,gate,budget=dev.activate(reader,pin,ctx,clock,run_reader)
    # Independently validate each stage before constructing any operational port.
    gate("admin_seed" if stage=="offline" else cli.PORTS[stage],scope,ctx)
    if stage in ("offline","authority","executor"):
        budget(scope,ctx)
    d=dev.record(reader,pin,ctx,clock())
    return scope,gate,budget,d["expires_at"]

def precheck(stage,env,ctx,*,request,clock):
    require(not any(k.startswith("REALDEV_") for k in env),"precheck must have no operational credentials")
    admission(stage,env,ctx,request=request,clock=clock)

def run_stage(stage,env,ctx,*,request,bind,write,clock,mono,eligibility):
    scope,gate,budget,approval_expiry=admission(stage,env,ctx,request=request,clock=clock)
    cli.secret_scope(stage,env)
    if stage=="offline":
        p=bind("admin_seed");ps.admin_seed_text(scope,ctx,p["api"],gate=gate)
        return
    now=clock()
    if stage=="authority":
        expires=min(now+3600,approval_expiry)
        require(expires-now>1800,"approval too short for acquisition")
        p=bind("issue")
        g=ps.issue_stage(scope,ctx,p["api"],p["pg"],p["signer"],gate=gate,now=now,expires=expires)
        cli.outputs("grant",g,write);return
    g=cli.unpack(env,"GRANT")
    a.check_grant(scope,g,now)
    require(g["body"]["expires"]<=approval_expiry,"grant outlives approval")
    p=bind(cli.PORTS[stage])
    if stage=="executor":
        e=ps.execute_stage(scope,g,ctx,p["api"],p["pg"],p["aws"],p["transport"],eligibility,gate=gate,budget_reader=budget,wall=clock,mono=mono)
        cli.outputs("execution",e,write);return
    if stage=="verifier":
        v=ps.verify_stage(scope,g,ctx,p["api"],p["pg"],p["aws"],eligibility,cli.unpack(env,"EXECUTION"),gate=gate,wall=clock)
        cli.outputs("verified",v,write);return
    if stage=="signer":
        v=cli.unpack(env,"VERIFIED")
        r,att=ps.sign_stage(scope,g,ctx,p["api"],v,env["VERIFIED_SHA"],p["signer"],p["run_metadata"],gate=gate,now=now)
        cli.outputs("terminal",{"receipt":r,"attestation":att},write);return
    t=cli.unpack(env,"TERMINAL");require(set(t)=={"receipt","attestation"},"terminal shape")
    if stage=="publisher":
        commit=ps.publish_stage(scope,g,ctx,p["api"],t["receipt"],t["attestation"],p["run_metadata"],gate=gate,now=now)
        cli.outputs("publication",{"commit":commit},write);return
    require(stage=="finish","stage")
    pub=cli.unpack(env,"PUBLICATION");require(set(pub)=={"commit"} and a.hx(pub["commit"],40),"publication")
    rs=ps.finish_stage(scope,g,ctx,p["api"],p["pg"],t["receipt"],t["attestation"],pub["commit"],p["run_metadata"],gate=gate,now=now)
    cli.outputs("completion",{"receipt_sha":rs},write)

def main(stage,mode):
    require(LIVE_ENABLED and dev.LIVE_ENABLED,"REALDEV_LIVE_ENTRY_DISABLED")
    env=os.environ;ctx=cli.identity(stage,env,code_digest())
    def request(method,path,body):
        return ports.github_request(method,path,body,env["GH_TOKEN"])
    clock=lambda:int(time.time())
    if mode=="precheck":
        precheck(stage,env,ctx,request=request,clock=clock);return
    require(mode=="execute","entry mode")
    def write(k,v):
        require(re.fullmatch("[a-z_]+",k) and re.fullmatch("[A-Za-z0-9+/=]+",v),"output format")
        with open(env["GITHUB_OUTPUT"],"a") as f:f.write(k+"="+v+"\n")
    run_stage(stage,env,ctx,request=request,bind=ports.bind,write=write,clock=clock,mono=time.monotonic,
        eligibility=(ROOT/"eligibility_metadata.json").read_bytes())

if __name__=="__main__":
    try:main(sys.argv[1],sys.argv[2]);print("STAGE_PASS")
    except Exception as e:print("STAGE_DENIED",type(e).__name__);sys.exit(1)
