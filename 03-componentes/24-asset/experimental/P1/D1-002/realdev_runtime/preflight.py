"""Real DEV connected preflight only; no market client or real seed/grant.
Uses CP62 credentials, artificial object, signed preflight evidence and
non-force Git CAS. On any unexpected result fail closed.
"""
import hashlib,json,os,re,sys,tempfile,subprocess,resource
from pathlib import Path
import probe as p
ANCHOR="experiment/asset-p1-d1-002-realdev-anchor"
ANCHOR_BASE="35d8daec3a319aef3d867b7a64ea87168c3f643f"
EXISTING_KEY="homologation/cp62/52514206927/probe.txt"
EXISTING_BYTES=b"CPS REALDEV credential probe CP62 run 52514206927\n"
def canon(obj):return (json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)+"\n").encode()
def digest(data):return hashlib.sha256(data).hexdigest()
def require(x,label):p.require(x,label)
def key(run):return "homologation/cp65/"+run+"/conditional.txt"
def payload(run):return ("CPS CP65 synthetic conditional marker "+run+"\n").encode()
def inv(mode,run):
    d=json.loads(p.aws(mode,["s3api","list-objects-v2","--bucket",p.BUCKET,"--prefix",key(run).rsplit("/",1)[0]+"/","--max-keys","10","--no-paginate","--output","json"]))
    require(d.get("IsTruncated") is False,"inventory truncated")
    rows=d.get("Contents",[]);require(len(rows)<=1,"unexpected marker count")
    return {x["Key"]:x["Size"] for x in rows}
def put_args(run,file):
    return ["s3api","put-object","--bucket",p.BUCKET,"--key",key(run),"--body",str(file),"--if-none-match","*"]
def executor(run):
    require(inv("RW",run)=={},"prefix occupied")
    with tempfile.TemporaryDirectory() as d:
        f=Path(d)/"marker";f.write_bytes(payload(run))
        p.aws("RW",put_args(run,f))
        p.marker("CP65_CONDITIONAL_INITIAL_PUT")
        # Only synthetic marker; same length, distinct content.
        f.write_bytes(b"X"+payload(run)[1:])
        p.aws("RW",put_args(run,f),denial=b"PreconditionFailed|\\b412\\b")
        p.marker("CP65_CONDITIONAL_DUPLICATE_REJECTED")
    require(inv("RW",run)=={key(run):len(payload(run))},"marker inventory")
def bounded_ro_read(k,n,expected,start=0):
    require(k==EXISTING_KEY or re.fullmatch(r"homologation/cp65/[0-9]{1,24}/conditional.txt",k) is not None,"read key")
    require(type(n) is int and type(start) is int and 0<=start<=64 and 0<n<=128 and len(expected)==n,"range bound")
    raw=json.loads(os.environ["REALDEV_DEV_S3_RO_JSON"])
    require(set(raw)=={"AWS_ENDPOINT_URL_S3","AWS_ACCESS_KEY_ID","AWS_SECRET_ACCESS_KEY","AWS_REGION"} and raw["AWS_ENDPOINT_URL_S3"]==p.S3 and raw["AWS_REGION"]=="us-east-1","RO pin")
    env=p.BASE|raw|{"AWS_DEFAULT_REGION":"us-east-1","AWS_EC2_METADATA_DISABLED":"true","AWS_MAX_ATTEMPTS":"1","AWS_RETRY_MODE":"standard","AWS_PAGER":"","AWS_SHARED_CREDENTIALS_FILE":"/dev/null"}
    with tempfile.TemporaryDirectory() as d:
        cfg=Path(d)/"config";cfg.write_text("[default]\ns3 =\n    addressing_style = path\n");env["AWS_CONFIG_FILE"]=str(cfg)
        target=Path(d)/"body"
        cmd=["aws","--endpoint-url",p.S3,"--region","us-east-1","--no-cli-pager","--cli-connect-timeout","10","--cli-read-timeout","15","s3api","get-object","--bucket",p.BUCKET,"--key",k,"--range",f"bytes={start}-{start+n-1}",str(target),"--output","json"]
        def cap():resource.setrlimit(resource.RLIMIT_FSIZE,(n,n))
        q=subprocess.run(cmd,env=env,preexec_fn=cap,capture_output=True,timeout=35)
        require(q.returncode==0,"bounded RO GET failure")
        result=json.loads(q.stdout);require(result.get("ContentLength")==n and target.stat().st_size==n and target.read_bytes()==expected,"RO range mismatch")
        require(result.get("ContentRange","").startswith(f"bytes {start}-{start+n-1}/"),"ContentRange")
def out(name,data):
    require(re.fullmatch(r"[a-z_]+",name) and re.fullmatch(r"[a-f0-9]+",data),"output shape")
    with open(os.environ["GITHUB_OUTPUT"],"a") as f:f.write(name+"="+data+"\n")
def bind(run):
    return {"kind":"CP65_PREFLIGHT_ONLY","run_id":run,"runner_sha":os.environ["GITHUB_SHA"],"anchor_base":ANCHOR_BASE,
            "marker_key":key(run),"marker_sha":digest(payload(run)),"sql_counts":[0]*8,"conditional_put":True,
            "range_verified":True,"formal_execution_authorized":False,"market_access":False}
def verifier(run):
    bounded_ro_read(EXISTING_KEY,7,EXISTING_BYTES[4:11],4)
    p.marker("CP65_EXISTING_RANGE")
    require(os.environ.get("EXECUTOR_RESULT")=="success","conditional test not successful")
    require(inv("RO",run)=={key(run):len(payload(run))},"RO marker inventory")
    bounded_ro_read(key(run),len(payload(run)),payload(run))
    p.marker("CP65_BOUNDED_RO_AND_ORIGINAL_BYTES")
    for role,schema,tables in [("control_verify","cps_realdev_control",("epoch","state","event")),("dev_verify","cps_realdev_dev",("run_scope","pair_scope","archive","artifact","manifest"))]:
        q="SELECT "+",".join("(SELECT count(*) FROM "+schema+"."+t+")" for t in tables)+";"
        require(p.pg(role,q)=="|".join(["0"]*len(tables)),"real tables not empty")
    p.marker("CP65_EIGHT_REAL_TABLES_EMPTY")
    out("evidence",canon(bind(run)).hex())
def checked_evidence(run,s):
    require(isinstance(s,str) and len(s)<4096 and re.fullmatch(r"[a-f0-9]+",s),"evidence shape")
    require(bytes.fromhex(s)==canon(bind(run)),"evidence mismatch")
    return bytes.fromhex(s)
def sign(data):
    secret=bytes.fromhex(os.environ["REALDEV_SIGNING_PKCS8_HEX"]);require(len(secret)==48,"PKCS8")
    with tempfile.TemporaryDirectory() as d:
        k=Path(d)/"key";k.write_bytes(secret);k.chmod(0o600)
        pub=p.call(["openssl","pkey","-inform","DER","-in",str(k),"-pubout","-outform","DER"])
        require(pub.hex()=="302a300506032b6570032100"+p.PUB,"public pin")
        m=Path(d)/"message";m.write_bytes(data)
        sig=p.call(["openssl","pkeyutl","-sign","-rawin","-keyform","DER","-inkey",str(k),"-in",str(m)])
        require(len(sig)==64,"signature size")
    return sig.hex()
def verify_sig(data,sig):
    require(re.fullmatch(r"[a-f0-9]{128}",sig) is not None,"signature shape")
    with tempfile.TemporaryDirectory() as d:
        k=Path(d)/"pub";k.write_bytes(bytes.fromhex("302a300506032b6570032100"+p.PUB))
        m=Path(d)/"msg";m.write_bytes(data);s=Path(d)/"sig";s.write_bytes(bytes.fromhex(sig))
        p.call(["openssl","pkeyutl","-verify","-rawin","-pubin","-keyform","DER","-inkey",str(k),"-in",str(m),"-sigfile",str(s)])
def authority(run):
    data=checked_evidence(run,os.environ["EVIDENCE"])
    sig=sign(data);verify_sig(data,sig);out("signature",sig)
    p.marker("CP65_AUTHORITY_SIGNED_PREFLIGHT")
def receipt(run):
    data=checked_evidence(run,os.environ["EVIDENCE"]);sig=os.environ["SIGNATURE"];verify_sig(data,sig)
    return canon({"body":json.loads(data),"signature":sig})
def gh(method,path,body=None):
    require(path.startswith("repos/"+p.REPO+"/"),"GitHub route")
    env=p.BASE|{"GH_TOKEN":os.environ["GH_TOKEN"],"GH_PROMPT_DISABLED":"1","GH_HOST":"github.com"}
    cmd=["gh","api","--method",method,path]
    if body is not None:cmd+=["--input","-"]
    return json.loads(p.call(cmd,env,canon(body) if body is not None else None,timeout=35))
def anchor_head():
    return gh("GET","repos/"+p.REPO+"/git/ref/heads/"+ANCHOR)["object"]["sha"]
def publish(run):
    import base64
    data=receipt(run);require(anchor_head()==ANCHOR_BASE,"anchor head moved")
    repo="repos/"+p.REPO
    base=gh("GET",repo+"/git/commits/"+ANCHOR_BASE)
    blob=gh("POST",repo+"/git/blobs",{"content":base64.b64encode(data).decode(),"encoding":"base64"})["sha"]
    tree=gh("POST",repo+"/git/trees",{"base_tree":base["tree"]["sha"],"tree":[{"path":"real-dev/preflight/"+run+".json","mode":"100644","type":"blob","sha":blob}]})["sha"]
    commit=gh("POST",repo+"/git/commits",{"message":"CP65 preflight-only evidence "+run,"tree":tree,"parents":[ANCHOR_BASE]})["sha"]
    require(re.fullmatch(r"[a-f0-9]{40}",commit),"commit")
    require(anchor_head()==ANCHOR_BASE,"anchor moved before CAS")
    actual=gh("PATCH",repo+"/git/refs/heads/"+ANCHOR,{"sha":commit,"force":False})["object"]["sha"]
    require(actual==commit and anchor_head()==commit,"CAS verification")
    out("anchor_commit",commit);p.marker("CP65_ANCHOR_NONFORCE_CAS")
def audit(run):
    import base64
    commit=os.environ["ANCHOR_COMMIT"];require(re.fullmatch(r"[a-f0-9]{40}",commit) and anchor_head()==commit,"anchor audit ref")
    repo="repos/"+p.REPO
    c=gh("GET",repo+"/git/commits/"+commit)
    require([x["sha"] for x in c["parents"]]==[ANCHOR_BASE],"anchor parent")
    b=gh("GET",repo+"/contents/real-dev/preflight/"+run+".json?ref="+commit)
    require(b["encoding"]=="base64" and base64.b64decode(b["content"])==receipt(run),"receipt readback")
    p.marker("CP65_INDEPENDENT_ANCHOR_READBACK")
if __name__=="__main__":
    try:
        run=p.context()
        stage=sys.argv[1];require(stage in ("executor","verifier","authority","publish","audit"),"stage")
        globals()[stage](run)
    except Exception as e:
        # never print command, response, credentials or secret.
        print("CP65_FAIL "+type(e).__name__,flush=True);sys.exit(1)
