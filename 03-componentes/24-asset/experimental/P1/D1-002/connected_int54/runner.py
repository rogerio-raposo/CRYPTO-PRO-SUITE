"""CP57 candidate adapter: explicit synthetic endpoints, six jobs/one attempt.
No market data access. Does not print secrets, subprocess stderr, or raw objects.
"""
import concurrent.futures, json, os, re, subprocess, sys, tempfile, time, urllib.request, urllib.error
from pathlib import Path
import protocol as p

ROOT=Path(__file__).resolve().parent
REPO="rogerio-raposo/CRYPTO-PRO-SUITE"
RUNNER="refs/heads/experiment/asset-p1-d1-002-connected-int54-runner"
ANCHOR="refs/heads/experiment/asset-p1-d1-002-int54-anchor"
ANCHOR_PATH="archive/experiments/asset-int54/anchor.json"
BUCKET="dev-homologation"
S3="https://br-bitter-wind-bldazqgn.storage.c-17.us-east-1.aws.neon.tech"
CONTROL="ep-round-sun-blgu7pi9.c-17.us-east-1.aws.neon.tech"
DEV="ep-red-dawn-blz2u4en.c-17.us-east-1.aws.neon.tech"
ROLES={"authority":(CONTROL,"cps_int54_authority_login"),"claim":(CONTROL,"cps_int54_claim_login"),"control_verify":(CONTROL,"cps_int54_control_verify_login"),"dev_ingest":(DEV,"cps_int54_dev_ingest_login"),"dev_verify":(DEV,"cps_int54_dev_verify_login")}
BASE_ENV={k:v for k,v in os.environ.items() if k in {"PATH","HOME","LANG","LC_ALL","SYSTEMROOT","SSL_CERT_FILE","SSL_CERT_DIR"}}
def guard(s):
    p.check_scope(s)
    p.require(s["signing_pub"]==p.PUB,"signer pin")
    p.require(os.environ.get("GITHUB_REPOSITORY")==REPO and os.environ.get("GITHUB_REF")==RUNNER and os.environ.get("GITHUB_RUN_ATTEMPT")=="1" and os.environ.get("GITHUB_EVENT_NAME")=="workflow_dispatch","runner identity")
    p.require(os.environ.get("EXPECTED_RUNNER_SHA")==os.environ.get("GITHUB_SHA") and p.hx(os.environ.get("GITHUB_SHA"),40),"runner commit")
    p.require(s["code_sha"]==code_hash(),"code pin")
    actual=Path(os.environ["GITHUB_WORKSPACE"])/".github/workflows/asset-int54-synthetic.yml"
    p.require(actual.read_bytes()==(ROOT/"workflow_candidate.yml").read_bytes(),"workflow pin")
def runtime_check():
    # Observe and constrain the hosted runtime before any service operation.
    # The hosted image is mutable; these are compatibility bounds, not an image digest.
    import shutil
    p.require(sys.version_info[:2] in {(3,12),(3,13)}, "python runtime")
    p.require(os.environ.get("RUNNER_OS")=="Linux" and os.environ.get("RUNNER_ARCH")=="X64","runner platform")
    observed={}
    for name,flags,pattern in (
        ("openssl",["version"],r"OpenSSL 3\.[0-9]+\.[0-9]+"),
        ("psql",["--version"],r"psql \(PostgreSQL\) (?:16|17|18)\.[0-9]+"),
        ("aws",["--version"],r"aws-cli/2\.[0-9]+\.[0-9]+")):
        p.require(shutil.which(name) is not None,"runtime dependency missing")
        proc=subprocess.run([name,*flags],env=BASE_ENV,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=10)
        match=re.search(pattern,(proc.stdout+proc.stderr).decode("ascii",errors="replace"))
        p.require(proc.returncode==0 and match is not None,"runtime version")
        observed[name]=match.group(0)
    print("RUNTIME_COMPATIBILITY_PASS Python "+str(sys.version_info.major)+"."+str(sys.version_info.minor)+" "+" ".join(observed.values()),flush=True)
def code_hash():
    names=["protocol.py","runner.py","plan.json","workflow_candidate.yml"]
    return p.sha(p.canon({n:p.sha((ROOT/n).read_bytes()) for n in names}))
class ClaimRejected(ValueError): pass
def command(args,env=None,data=None,timeout=45,deny=None):
    z=subprocess.run(args,input=data,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env or BASE_ENV,timeout=timeout)
    if deny:
        p.require(z.returncode!=0 and deny in z.stderr,"expected denial not observed");return b""
    if z.returncode and b"P0001" in z.stderr and b"claim rejected" in z.stderr: raise ClaimRejected("claim rejected by SQL")
    p.require(z.returncode==0,"external command failed")
    return z.stdout
def q(x):
    if type(x) is int:return str(x)
    p.require(isinstance(x,str) and re.fullmatch(r"[A-Za-z0-9_./|-]+",x),"noncanonical SQL literal")
    return "'"+x+"'"
def sql(role,statement,deny=None):
    h,u=ROLES[role]; secret=os.environ.get("INT54_"+role.upper()+"_PASSWORD","")
    p.require(bool(secret),"SQL secret missing")
    env=BASE_ENV|{"PGHOST":h,"PGPORT":"5432","PGDATABASE":"cps_asset","PGUSER":u,"PGPASSWORD":secret,"PGSSLMODE":"verify-full","PGSSLROOTCERT":"/etc/ssl/certs/ca-certificates.crt","PGCONNECT_TIMEOUT":"15","PGOPTIONS":"-c statement_timeout=20000"}
    return command(["psql","-X","-qAt","-v","ON_ERROR_STOP=1","-v","VERBOSITY=verbose","-w"],env,statement.encode(),deny=deny).decode().strip()
def login(role):
    expected=ROLES[role][1]
    actual=sql(role,"SELECT current_user||'|'||session_user||'|'||current_database()||'|'||pg_has_role(current_user,'neon_superuser','member')::text;")
    p.require(actual==f"{expected}|{expected}|cps_asset|false","SQL identity")
def json_rows(role,qry):
    return json.loads(sql(role,"SELECT coalesce(json_agg(t),'[]'::json) FROM ("+qry+") t;"))
def aws(s,mode,args,deny=None):
    raw=json.loads(os.environ["INT54_DEV_S3_"+mode+"_JSON"])
    p.require(set(raw)=={"AWS_ENDPOINT_URL_S3","AWS_ACCESS_KEY_ID","AWS_SECRET_ACCESS_KEY","AWS_REGION"} and raw["AWS_ENDPOINT_URL_S3"]==S3 and raw["AWS_REGION"]=="us-east-1","S3 config pin")
    env=BASE_ENV|raw|{"AWS_DEFAULT_REGION":"us-east-1","AWS_EC2_METADATA_DISABLED":"true","AWS_MAX_ATTEMPTS":"2","AWS_RETRY_MODE":"standard","AWS_PAGER":"","AWS_CONFIG_FILE":"/dev/null","AWS_SHARED_CREDENTIALS_FILE":"/dev/null"}
    with tempfile.TemporaryDirectory() as d:
        cfg=Path(d)/"config";cfg.write_text("[default]\ns3 =\n    addressing_style = path\n")
        env["AWS_CONFIG_FILE"]=str(cfg)
        return command(["aws","--endpoint-url",S3,"--region","us-east-1","--no-cli-pager",*args],env,timeout=240,deny=deny)
def prefix(s):return "int54-synthetic/"+s["run_id"]+"/"
def inventory(s,mode):
    x=json.loads(aws(s,mode,["s3api","list-objects-v2","--bucket",BUCKET,"--prefix",prefix(s),"--output","json"]))
    p.require(not x.get("IsTruncated",False),"truncated inventory")
    out={}
    for i in x.get("Contents",[]):
        k=i["Key"];p.require(k.startswith(prefix(s)) and "/" not in k[len(prefix(s)):] and k not in out,"object key")
        out[k]=int(i["Size"])
    p.require(sum(out.values())<=p.CAP,"object cap");return out
def put_files(s,files):
    p.require(not inventory(s,"RW"),"nonempty prefix")
    with tempfile.TemporaryDirectory() as d:
        for k,v in files.items(): (Path(d)/k).write_bytes(v)
        aws(s,"RW",["s3","cp",d,"s3://"+BUCKET+"/"+prefix(s),"--recursive","--only-show-errors","--no-progress"])
    p.require(inventory(s,"RW")=={prefix(s)+k:len(v) for k,v in files.items()},"upload inventory")
def get_files(s,pairs):
    inv=inventory(s,"RO")
    names={n for a,m in pairs for n in p.file_names(a,m)}|{"manifest.json"}
    p.require(set(inv)=={prefix(s)+k for k in names},"S3 expected inventory")
    with tempfile.TemporaryDirectory() as d:
        aws(s,"RO",["s3","cp","s3://"+BUCKET+"/"+prefix(s),d,"--recursive","--only-show-errors","--no-progress"])
        files={x.name:x.read_bytes() for x in Path(d).iterdir() if x.is_file()}
    p.require({prefix(s)+k:len(v) for k,v in files.items()}==inv,"download inventory")
    return files
def git_api(method,path,body=None):
    p.require(path.startswith("/repos/"+REPO+"/"),"Git repository pin")
    tok=os.environ.get("GH_TOKEN","");p.require(bool(tok),"Git token missing")
    req=urllib.request.Request("https://api.github.com"+path,data=None if body is None else p.canon(body),method=method,headers={"Authorization":"Bearer "+tok,"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28","Content-Type":"application/json","User-Agent":"CPS-int54-synthetic"})
    with urllib.request.urlopen(req,timeout=20) as z:return json.load(z)
def gp(x):return "/repos/"+REPO+"/git/"+x
def head():return git_api("GET",gp("ref/"+ANCHOR.removeprefix("refs/")))["object"]["sha"]
def genesis(s):
    return p.MODE|{"kind":"GENESIS","epoch_id":s["epoch_id"],"run_id":s["run_id"],"seed_head":s["seed_head"],"signing_pub":s["signing_pub"],"code_sha":s["code_sha"]}
def anchor_content(commit):
    import base64
    obj=git_api("GET","/repos/"+REPO+"/contents/"+ANCHOR_PATH+"?ref="+commit)
    p.require(obj["encoding"]=="base64","anchor encoding")
    return json.loads(base64.b64decode(obj["content"]))
def ensure_genesis(s):
    h=head();p.require(h==s["seed_git_sha"] and anchor_content(h)==genesis(s),"external genesis mismatch")
def output(k,v):
    p.require(re.fullmatch(r"[a-z_]+",k),"output key")
    with open(os.environ["GITHUB_OUTPUT"],"a") as f:f.write(k+"="+p.canon(v).decode().strip()+"\n")
def input_json(name):return json.loads(os.environ[name])
def state(s):
    rows=json_rows("control_verify","SELECT status,grant_sha,claim_head,manifest_sha,receipt_sha FROM cps_int54_control.state WHERE epoch_id="+q(s["epoch_id"]))
    p.require(len(rows)==1,"state cardinality");return rows[0]
def validate_control(s,g,c,status):
    x=state(s);p.require(x["status"]==status and x["grant_sha"]==g and x["claim_head"]==c,"control state")
    ep=json_rows("control_verify","SELECT * FROM cps_int54_control.epoch WHERE epoch_id="+q(s["epoch_id"]))
    p.require(len(ep)==1 and (ep[0]|{"authorization":ep[0]["is_authorization"]})==({k:v for k,v in s.items() if k!="authorization"}|{"is_authorization":False,"authorization":False}),"control epoch")
    return x
def verify_metadata(s,c,m):
    rr=q(s["run_id"])
    scope=json_rows("dev_verify","SELECT * FROM cps_int54_dev.run_scope WHERE run_id="+rr)
    p.require(scope==[{"run_id":s["run_id"],"scope_sha":s["scope_sha"],"mode":"SYNTHETIC_ONLY","phase":"DEV","is_authorization":False,"prefix":prefix(s)}],"DEV scope")
    pairs=json_rows("dev_verify","SELECT asset,month FROM cps_int54_dev.pair_scope WHERE run_id="+rr+" ORDER BY asset,month")
    p.require([(a["asset"],a["month"]) for a in pairs]==p.plan(ROOT/"plan.json"),"DEV pair scope")
    rows=json_rows("dev_verify","SELECT asset,month,zip_sha,checksum_sha,zip_bytes,checksum_bytes FROM cps_int54_dev.archive WHERE run_id="+rr+" ORDER BY asset,month")
    p.require(rows==m["archives"],"DEV metadata")
    x=json_rows("dev_verify","SELECT claim_head,manifest_sha,archive_count FROM cps_int54_dev.manifest WHERE run_id="+rr)
    p.require(x==[{"claim_head":c,"manifest_sha":p.sha(p.canon(m)),"archive_count":124}],"DEV manifest")
def main(stage,s):
    guard(s);runtime_check();pairs=p.plan(ROOT/"plan.json");now=int(time.time())
    if stage=="issue":
        ensure_genesis(s);login("authority")
        sql("authority","SELECT 1 FROM cps_int54_control.state LIMIT 0;",deny=b"42501")
        grant=p.sign(p.grant_body(s,now),os.environ["INT54_SIGNING_PKCS8_HEX"],p.PUB)
        g=p.check_grant(s,grant,now);b=grant["body"]
        sql("authority","SELECT cps_int54_control.issue("+",".join(map(q,[s["epoch_id"],s["run_id"],s["scope_sha"],s["seed_head"],s["seed_git_sha"],g,b["not_before"],b["expires"]]))+");")
        output("grant",grant);return
    grant=input_json("GRANT");g=p.check_grant(s,grant,now);c=p.claim_head(s,g)
    if stage=="ingest":
        ensure_genesis(s);login("claim");login("dev_ingest")
        sql("claim","SELECT 1 FROM cps_int54_control.epoch LIMIT 0;",deny=b"42501")
        sql("dev_ingest","SELECT 1 FROM cps_int54_dev.archive LIMIT 0;",deny=b"42501")
        rr=q(s["run_id"])
        ds=json_rows("dev_ingest","SELECT * FROM cps_int54_dev.run_scope WHERE run_id="+rr)
        pp=json_rows("dev_ingest","SELECT asset,month FROM cps_int54_dev.pair_scope WHERE run_id="+rr+" ORDER BY asset,month")
        p.require(ds==[{"run_id":s["run_id"],"scope_sha":s["scope_sha"],"mode":"SYNTHETIC_ONLY","phase":"DEV","is_authorization":False,"prefix":prefix(s)}] and [(x["asset"],x["month"]) for x in pp]==pairs,"DEV scope")
        call="SELECT cps_int54_control.claim("+",".join(map(q,[s["epoch_id"],s["run_id"],s["scope_sha"],s["seed_head"],s["seed_git_sha"],g]))+");"
        # Two simultaneous claims: exactly one success; no automatic retry.
        def attempt():
            try:return sql("claim",call)
            except ClaimRejected:return None
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex: results=list(ex.map(lambda _:attempt(),range(2)))
        p.require(sorted(x for x in results if x is not None)==[c],"claim race failed")
        files,m=p.materialize(s,g,c,pairs);put_files(s,files)
        vals=",".join("("+",".join(map(q,[s["run_id"],r["asset"],r["month"],r["zip_sha"],r["checksum_sha"],r["zip_bytes"],r["checksum_bytes"]]))+")" for r in m["archives"])
        sql("dev_ingest","BEGIN; INSERT INTO cps_int54_dev.archive(run_id,asset,month,zip_sha,checksum_sha,zip_bytes,checksum_bytes) VALUES "+vals+"; INSERT INTO cps_int54_dev.manifest(run_id,claim_head,manifest_sha,archive_count) VALUES ("+",".join(map(q,[s["run_id"],c,p.sha(p.canon(m)),124]))+"); COMMIT;")
        return
    if stage in ("verify","reconcile"):
        login("control_verify");login("dev_verify")
        x=validate_control(s,g,c,"CLAIMED" if stage=="verify" else "COMPLETE")
        files=get_files(s,pairs);m=p.verify_files(s,g,c,pairs,files);h=p.sha(p.canon(m));verify_metadata(s,c,m)
        if stage=="verify":
            ensure_genesis(s)
            # Verify denied RO PUT only on the unique synthetic test prefix.
            with tempfile.TemporaryDirectory() as d:
                z=Path(d)/"probe";z.write_bytes(b"synthetic negative")
                aws(s,"RO",["s3api","put-object","--bucket",BUCKET,"--key",prefix(s)+"negative-write-probe","--body",str(z)],deny=b"AccessDenied")
            output("manifest_sha",h);return
        receipt=input_json("RECEIPT");r=p.check_terminal(s,g,c,h,receipt)
        p.require(x["manifest_sha"]==h and x["receipt_sha"]==r,"terminal SQL")
        events=json_rows("control_verify","SELECT seq,action,event_head FROM cps_int54_control.event WHERE epoch_id="+q(s["epoch_id"])+" ORDER BY seq")
        p.require(events==[{"seq":1,"action":"ISSUE","event_head":g},{"seq":2,"action":"CLAIM","event_head":c},{"seq":3,"action":"COMPLETE","event_head":r}],"event chain")
        current=head();commit=git_api("GET",gp("commits/"+current))
        p.require([x["sha"] for x in commit["parents"]]==[s["seed_git_sha"]] and anchor_content(current)==receipt,"external publication")
        print("SYNTHETIC_RECONCILIATION_PASS archive_count=124 object_count=249 manifest_sha="+h+" receipt_sha="+r+" git_sha="+current);return
    h=input_json("MANIFEST_SHA");p.require(p.hx(h,64),"manifest hash")
    if stage=="terminal":
        ensure_genesis(s);login("authority")
        rec=p.sign(p.terminal_body(s,g,c,h),os.environ["INT54_SIGNING_PKCS8_HEX"],p.PUB)
        r=p.check_terminal(s,g,c,h,rec)
        sql("authority","SELECT cps_int54_control.finish("+",".join(map(q,[s["epoch_id"],s["run_id"],s["scope_sha"],g,c,h,r]))+");")
        output("receipt",rec);return
    if stage=="publish":
        rec=input_json("RECEIPT");p.check_terminal(s,g,c,h,rec);ensure_genesis(s)
        old=s["seed_git_sha"];base=git_api("GET",gp("commits/"+old))
        tree=git_api("POST",gp("trees"),{"base_tree":base["tree"]["sha"],"tree":[{"path":ANCHOR_PATH,"mode":"100644","type":"blob","content":p.canon(rec).decode()}]})
        new=git_api("POST",gp("commits"),{"message":"INT54 synthetic receipt only","tree":tree["sha"],"parents":[old]})["sha"]
        created=git_api("GET",gp("commits/"+new))
        p.require([x["sha"] for x in created["parents"]]==[old] and head()==old,"stale anchor")
        git_api("PATCH",gp("refs/"+ANCHOR.removeprefix("refs/")),{"sha":new,"force":False})
        p.require(head()==new,"publication verification");output("published",new);return
    raise ValueError("stage")
if __name__=="__main__":
    try:
        p.require(len(sys.argv)==2,"stage argument")
        main(sys.argv[1],json.loads((ROOT/"scope.json").read_bytes()))
        print("STAGE_PASS "+sys.argv[1])
    except Exception:
        # Never emit raw SQL, environment, credentials, response bodies or traceback.
        print("STAGE_REJECTED "+(sys.argv[1] if len(sys.argv)==2 and sys.argv[1] in {"issue","ingest","verify","terminal","publish","reconcile"} else "unknown"),file=sys.stderr);sys.exit(1)
