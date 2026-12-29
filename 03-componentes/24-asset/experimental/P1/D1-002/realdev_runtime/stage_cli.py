"""Seven-stage CLI candidate. Actual entry is denied until separate governance
key provision and workflow deployment; only synthetic injected tests can run now.
Outputs are small canonical data, never market bytes or credentials.
"""
import base64,json,os,re,sys,time
from pathlib import Path
from source_contract import canonical,sha,ContractError
from real_dev_contract import require
import real_dev_acquirer as a
import runtime_bridge as bridge
import production_stages as ps
import production_ports as ports
import activation_contract as ac
import deployment_contract as dc
import lifecycle_candidate as life

JOBS=("offline","authority","executor","verifier","signer","publisher","finish")
SECRETS={
 "offline":set(),"authority":{"REALDEV_AUTHORITY_SQL_PASSWORD","REALDEV_SIGNING_PKCS8_HEX"},
 "executor":{"REALDEV_CLAIM_SQL_PASSWORD","REALDEV_DEV_INGEST_SQL_PASSWORD","REALDEV_DEV_S3_RW_JSON"},
 "verifier":{"REALDEV_CONTROL_VERIFY_SQL_PASSWORD","REALDEV_DEV_VERIFY_SQL_PASSWORD","REALDEV_DEV_S3_RO_JSON"},
 "signer":{"REALDEV_SIGNING_PKCS8_HEX"},"publisher":set(),"finish":{"REALDEV_AUTHORITY_SQL_PASSWORD"}}
PORTS={"authority":"issue","executor":"execute","verifier":"verify","signer":"sign","publisher":"publish","finish":"finish"}
MAX_PAYLOAD=16384
def identity(stage,env,code_sha):
    require(stage in JOBS and env.get("GITHUB_JOB")==stage and env.get("GITHUB_REPOSITORY")==life.REPO and
      env.get("GITHUB_REF")=="refs/heads/"+life.RUNNER_BRANCH and env.get("GITHUB_EVENT_NAME")=="workflow_dispatch" and
      env.get("GITHUB_RUN_ATTEMPT")=="1" and env.get("GITHUB_WORKFLOW_REF")==
      life.REPO+"/"+life.WORKFLOW+"@refs/heads/"+life.RUNNER_BRANCH,"workflow identity")
    rid=env.get("GITHUB_RUN_ID","")
    require(re.fullmatch(r"[1-9][0-9]{0,19}",rid) is not None,"run id")
    return ps.RunContext(env.get("GITHUB_SHA"),int(rid),code_sha)
def secret_scope(stage,env):
    require({k for k in env if k.startswith("REALDEV_")}==SECRETS[stage] and all(env[k] for k in SECRETS[stage]),"stage secret scope")
def encode(d):
    raw=canonical(d);require(0<len(raw)<=MAX_PAYLOAD,"output length")
    return base64.b64encode(raw).decode(),sha(raw)
def unpack(env,name):
    value=env.get(name,"");digest=env.get(name+"_SHA","")
    require(isinstance(value,str) and 0<len(value)<=4*((MAX_PAYLOAD+2)//3) and a.hx(digest,64),"needs envelope")
    raw=base64.b64decode(value,validate=True);require(0<len(raw)<=MAX_PAYLOAD and sha(raw)==digest,"needs digest")
    d=json.loads(raw);require(canonical(d)==raw and type(d) is dict,"canonical needs")
    return d
def outputs(name,d,write):
    val,digest=encode(d)
    write(name,val);write(name+"_sha",digest)
def run_stage(stage,env,ctx,*,reader,mailbox,bind,write,clock,mono,public_key,eligibility):
    require(a.hx(public_key,64) and public_key!=a.PUBLIC_PIN,"governance key not provisioned")
    secret_scope(stage,env)
    raw=mailbox(ctx) if stage=="offline" else canonical(unpack(env,"CAPSULE"))
    scope,gate,budget=dc.activate(raw,reader,ctx,clock,public_key=public_key)
    if stage=="offline":
        budget(scope,ctx)
        # read-only exact genesis/activation validation before jobs with secrets
        p=bind("admin_seed");ps.admin_seed_text(scope,ctx,p["api"],gate=gate)
        outputs("capsule",dc.decode(raw),write);return
    p=bind(PORTS[stage]);now=clock()
    if stage=="authority":
        budget(scope,ctx)
        g=ps.issue_stage(scope,ctx,p["api"],p["pg"],p["signer"],gate=gate,now=now,expires=now+3600)
        outputs("grant",g,write);return
    g=unpack(env,"GRANT")
    if stage=="executor":
        e=ps.execute_stage(scope,g,ctx,p["api"],p["pg"],p["aws"],p["transport"],eligibility,gate=gate,budget_reader=budget,wall=clock,mono=mono)
        outputs("execution",e,write);return
    if stage=="verifier":
        v=ps.verify_stage(scope,g,ctx,p["api"],p["pg"],p["aws"],eligibility,unpack(env,"EXECUTION"),gate=gate,wall=clock)
        outputs("verified",v,write);return
    if stage=="signer":
        v=unpack(env,"VERIFIED")
        r,att=ps.sign_stage(scope,g,ctx,p["api"],v,env["VERIFIED_SHA"],p["signer"],p["run_metadata"],gate=gate,now=now)
        outputs("terminal",{"receipt":r,"attestation":att},write);return
    t=unpack(env,"TERMINAL");require(set(t)=={"receipt","attestation"},"terminal shape")
    if stage=="publisher":
        commit=ps.publish_stage(scope,g,ctx,p["api"],t["receipt"],t["attestation"],p["run_metadata"],gate=gate,now=now)
        outputs("publication",{"commit":commit},write);return
    require(stage=="finish","stage")
    pub=unpack(env,"PUBLICATION");require(set(pub)=={"commit"} and a.hx(pub["commit"],40),"publication")
    rs=ps.finish_stage(scope,g,ctx,p["api"],p["pg"],t["receipt"],t["attestation"],pub["commit"],p["run_metadata"],gate=gate,now=now)
    outputs("completion",{"receipt_sha":rs},write)

def main(stage):
    # No environment, network, output or credential access before this guard.
    require(dc.CONTROL_PLANE_PUBLIC_KEY is not None,"REALDEV_LIVE_ENTRY_DISABLED")
    env=os.environ;ctx=identity(stage,env,bridge.code_digest());secret_scope(stage,env)
    def request(method,path,body):return ports.github_request(method,path,body,env["GH_TOKEN"])
    def write(k,v):
        require(re.fullmatch("[a-z_]+",k) and re.fullmatch("[A-Za-z0-9+/=]+",v),"output format")
        with open(env["GITHUB_OUTPUT"],"a") as f:f.write(k+"="+v+"\n")
    run_stage(stage,env,ctx,reader=ac.github_record_reader(request),mailbox=lambda c:dc.read_mailbox(request,c),
      bind=ports.bind,write=write,clock=lambda:int(time.time()),mono=time.monotonic,
      public_key=dc.CONTROL_PLANE_PUBLIC_KEY,eligibility=(Path(__file__).parent/"eligibility_metadata.json").read_bytes())
if __name__=="__main__":
    try:main(sys.argv[1]);print("STAGE_PASS")
    except Exception as e:print("STAGE_DENIED",type(e).__name__);sys.exit(1)
