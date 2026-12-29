"""Read-only hosted DAG rehearsal. Synthetic deterministic fixture only.
No production key, database, market transport, real anchor or market body.
Only publisher may GET two bounded GitHub metadata endpoints.
"""
import base64, hashlib, http.client, json, os, re, ssl, subprocess, sys
from pathlib import Path
from unittest.mock import Mock, patch
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
import lifecycle_candidate as life
import real_dev_acquirer as a
import real_dev_runtime as runtime
import test_real_dev_pipeline as fixtures
from test_lifecycle_candidate import FakeGit
from real_dev_contract import require
from real_dev_verifier import verify_preparation
from source_contract import canonical, sha, ContractError

ROOT=Path(__file__).resolve().parent
NAMES={"offline","authority","executor","verifier","publisher"}
NOW=1000
def identity(env):
    require(env.get("GITHUB_REPOSITORY")==life.REPO and env.get("GITHUB_REF")=="refs/heads/"+life.RUNNER_BRANCH and
            env.get("GITHUB_RUN_ATTEMPT")=="1" and env.get("GITHUB_EVENT_NAME")=="workflow_dispatch","rehearsal context")
    runner=env.get("GITHUB_SHA");rid=env.get("GITHUB_RUN_ID","")
    require(a.hx(runner,40) and runner==env.get("EXPECTED_RUNNER_SHA") and re.fullmatch(r"[1-9][0-9]{0,19}",rid),"run identity")
    require(not any(k.startswith("REALDEV_") for k in env),"real secret environment denied")
    return runner,int(rid)

def github_read(path,token):
    require(bool(token) and re.fullmatch(r"/repos/rogerio-raposo/CRYPTO-PRO-SUITE/actions/runs/[1-9][0-9]{0,19}(?:/attempts/1/jobs\?per_page=100)?",path),"read route")
    conn=http.client.HTTPSConnection("api.github.com",443,timeout=15,context=ssl.create_default_context())
    try:
        conn.request("GET",path,headers={"Authorization":"Bearer "+token,"Accept":"application/vnd.github+json","User-Agent":"CPS-hosted-rehearsal","X-GitHub-Api-Version":"2022-11-28","Accept-Encoding":"identity"})
        r=conn.getresponse();require(r.status==200 and not r.getheader("Link") and r.getheader("Content-Encoding") in (None,"identity"),"GitHub response")
        b=r.read(1024*1024+1);require(len(b)<=1024*1024,"GitHub metadata cap")
        return json.loads(b)
    finally:conn.close()

def trusted_metadata(read,runner,rid):
    url="/"+life.ROUTE+"/actions/runs/"+str(rid)
    run=read(url);listing=read(url+"/attempts/1/jobs?per_page=100")
    jobs=listing["jobs"]
    require(type(jobs) is list and listing["total_count"]==len(jobs)==5 and {j["name"] for j in jobs}==NAMES,"exact jobs")
    require(len({j["id"] for j in jobs})==5,"unique job ids")
    # Attempt is bound by the fixed attempt-specific endpoint. Some API
    # responses omit this redundant field; conflicting explicit fields fail.
    normalized=[]
    for j in jobs:
        require(j.get("run_attempt",1)==1 and j["run_id"]==rid and j["head_sha"]==runner,"job identity")
        if j["name"]!="publisher":require(j["status"]=="completed" and j["conclusion"]=="success","predecessor success")
        else:require(j["status"]=="in_progress" and j["conclusion"] is None,"current publisher")
        normalized.append(j|{"run_attempt":1})
    life.validate_run(run,normalized,runner_sha=runner,run_id=rid)
    return run,normalized

def input_digest(env,name,expected):
    require(a.hx(env.get(name),64) and env[name]==expected,"needs "+name)

def output(name,value):
    require(re.fullmatch(r"[a-z_]+",name) and re.fullmatch(r"[A-Za-z0-9+/=]+",value),"output format")
    with open(os.environ["GITHUB_OUTPUT"],"a") as f:f.write(name+"="+value+"\n")

def encode(x):return base64.b64encode(canonical(x)).decode()
def decode(x):
    require(isinstance(x,str) and 0<len(x)<=8192,"verified output size")
    b=base64.b64decode(x,validate=True);v=json.loads(b)
    require(canonical(v)==b,"canonical verified output");return v

def build(runner,rid):
    # Deliberately public, test-only key. Never accepted by actual production pin.
    seed=hashlib.sha256(("CPS-PUBLIC-FIXTURE-CP68|"+runner+"|"+str(rid)).encode()).digest()
    key=Ed25519PrivateKey.from_private_bytes(seed)
    with patch.object(fixtures,"Ed25519PrivateKey") as factory:
        factory.generate.return_value=key
        p=fixtures.TestPipeline("test_full_pipeline");p.setUp()
    pub=p.scope["signing_pub"]
    require(pub!=runtime.PUBLIC_PIN,"production signer forbidden")
    for mod in (runtime,life):
        patcher=patch.object(mod,"PUBLIC_PIN",pub);patcher.start();p.addCleanup(patcher.stop)
    scope=p.scope|{"run_id":sha(seed)[:32],"epoch_id":"REAL-DEV-REHEARSAL-"+str(rid),"seed_git_sha":"0"*40}
    scope.update(scope_sha=a.scope_hash(scope),seed_head=a.seed_hash(scope))
    api=FakeGit();scope,sql=life.seed_candidate(api,scope,"2"*64)
    # SQL text deliberately remains in memory; no execution.
    require(len(sql)==2,"seed candidate")
    sign=lambda b:key.sign(b).hex()
    pg=Mock();grant=runtime.issue(pg,scope,sign,lambda c,path:life.read_blob(api,c,path),now=NOW,expires=4400,code_sha="2"*64)
    require(pg.call_count==1,"mock issuance")
    p.scope,p.grant=scope,grant
    return p,api,scope,grant,sign

def authority_digest(scope,grant,runner,rid):
    return sha(canonical({"kind":"SYNTHETIC_ONLY","runner":runner,"run":rid,"scope":scope,"grant":grant}))

def pipeline(p,scope,grant,*,verify):
    # Only in-memory transport from checked-in artificial fixture generator.
    fixtures.TestPipeline.setUpClass()
    result=p.run_candidate()
    require(len(p.calls)==248 and len(p.storage.objects)==329,"fixture inventory")
    digest=sha(canonical({k:sha(v) for k,v in p.storage.objects.items()}))
    if not verify:return digest,None
    prefix=a.prefix(scope)
    raw={k[len(prefix+"raw/"):]:v for k,v in p.storage.objects.items() if k.startswith(prefix+"raw/")}
    prepared={k[len(prefix+"prepared/"):]:v for k,v in p.storage.objects.items() if k.startswith(prefix+"prepared/")}
    v=verify_preparation(raw,prepared,p.elig,run_id=scope["run_id"])
    for k in ("manifest_sha256","raw_bytes","prepared_bytes","archive_records","artifact_records"):
        require(v[k]==result[k],"fixture reconstruction "+k)
    verified=dict(kind="REAL_DEV_VERIFIED_PREPARATION",epoch_id=scope["epoch_id"],run_id=scope["run_id"],scope_sha=scope["scope_sha"],
        grant_sha=sha(canonical(grant)),claim_head=a.expected_claim(scope,sha(canonical(grant))),manifest_sha=v["manifest_sha256"],
        raw_bytes=v["raw_bytes"],prepared_bytes=v["prepared_bytes"],gap_occurrences=v["gap_occurrences"],status=v["status"],formal_execution_authorized=False)
    return digest,verified

def tools_inventory():
    patterns={"aws":r"aws-cli/2\.[0-9]+\.[0-9]+","psql":r"psql \(PostgreSQL\) (?:16|17|18)\.[0-9]+","gh":r"gh version 2\.[0-9]+\.[0-9]+","git":r"git version 2\.[0-9]+\.[0-9]+","openssl":r"OpenSSL 3\.[0-9]+\.[0-9]+"}
    import shutil
    import platform
    print("HOST_RUNTIME",platform.python_version(),os.environ.get("ImageOS","unknown"),os.environ.get("ImageVersion","unknown"))
    for name,pattern in patterns.items():
        entry=Path(shutil.which(name) or "/nonexistent")
        path=entry.resolve(strict=True)
        # Debian pg_wrapper selects the client by argv[0]; invoke the same
        # entry point as the runtime, not the resolved wrapper filename.
        raw=subprocess.check_output([str(entry),"version" if name=="openssl" else "--version"],stderr=subprocess.STDOUT,timeout=10).decode()
        with path.open("rb") as f:digest=hashlib.file_digest(f,"sha256").hexdigest()
        print("HOST_TOOL",name,raw.splitlines()[0],digest,flush=True)
        require(re.match(pattern,raw) is not None,"tool family "+name)
    print("HOST_TOOL_FAMILIES_VERIFIED")

def main(stage):
    runner,rid=identity(os.environ)
    if stage=="inventory":tools_inventory();return
    require(stage in NAMES-{"offline"},"stage")
    p,api,s,g,sign=build(runner,rid)
    try:
        auth=authority_digest(s,g,runner,rid)
        if stage=="authority":
            output("authority_digest",auth);print("SYNTHETIC_AUTHORITY_OK");return
        input_digest(os.environ,"AUTHORITY_DIGEST",auth)
        if stage=="executor":
            digest,_=pipeline(p,s,g,verify=False);output("execution_digest",digest);print("SYNTHETIC_EXECUTOR_OK",digest);return
        if stage=="verifier":
            digest,v=pipeline(p,s,g,verify=True);input_digest(os.environ,"EXECUTION_DIGEST",digest)
            output("verified",encode(v));output("verified_digest",sha(canonical(v)));print("SYNTHETIC_VERIFIER_OK",sha(canonical(v)));return
        v=decode(os.environ["VERIFIED"]);input_digest(os.environ,"VERIFIED_DIGEST",sha(canonical(v)))
        run,jobs=trusted_metadata(lambda path:github_read(path,os.environ["GH_READ_TOKEN"]),runner,rid)
        receipt,att=life.terminal_candidate(s,g,v,run,jobs,os.environ["VERIFIED_DIGEST"],sign,runner_sha=runner,run_id=rid,now=NOW)
        commit=life.publish_terminal(api,s,g,receipt,att,now=NOW)
        pg=Mock();life.finish_candidate(api,pg,s,g,receipt,att,commit,now=NOW)
        require(pg.call_count==1 and sum(m=="PATCH" for m,_,_ in api.writes)==2,"mock finish")
        print("TRUSTED_GITHUB_RUN_AND_NEEDS_PASS",rid,sha(canonical(att)))
        print("SYNTHETIC_TERMINAL_MOCK_PASS",sha(canonical(receipt)))
    finally:p.doCleanups()

if __name__=="__main__":
    try:main(sys.argv[1])
    except (ContractError,ValueError,KeyError,TypeError,OSError) as e:
        # Never echo exception data from remote response or environment.
        print("REHEARSAL_DENIED",type(e).__name__);sys.exit(1)
