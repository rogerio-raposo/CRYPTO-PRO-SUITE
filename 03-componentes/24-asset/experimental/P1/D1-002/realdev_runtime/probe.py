"""Connected credential probe only. No market requests, grant or SQL writes."""
import hashlib, json, os, re, subprocess, sys, tempfile
from pathlib import Path

REPO = "rogerio-raposo/CRYPTO-PRO-SUITE"
REF = "refs/heads/experiment/asset-p1-d1-002-real-dev-runner"
CONTROL = "ep-round-sun-blgu7pi9.c-17.us-east-1.aws.neon.tech"
DEV = "ep-super-cake-bmunmu41.c-18.us-east-1.aws.neon.tech"
SYNTH_DEV = "ep-red-dawn-blz2u4en.c-17.us-east-1.aws.neon.tech"
S3 = "https://br-sweet-star-bmy4pcjp.storage.c-18.us-east-1.aws.neon.tech"
SYNTH_S3 = "https://br-bitter-wind-bldazqgn.storage.c-17.us-east-1.aws.neon.tech"
BUCKET = "dev-real"
PUB = "47a9429d2777e360b99173e873bd9c1fe60b56ffcd5e70bf3623cabe8437b150"
ROLES = {
    "authority": (CONTROL, "cps_realdev_authority_login", "REALDEV_AUTHORITY_SQL_PASSWORD"),
    "claim": (CONTROL, "cps_realdev_claim_login", "REALDEV_CLAIM_SQL_PASSWORD"),
    "control_verify": (CONTROL, "cps_realdev_control_verify_login", "REALDEV_CONTROL_VERIFY_SQL_PASSWORD"),
    "dev_ingest": (DEV, "cps_realdev_dev_ingest_login", "REALDEV_DEV_INGEST_SQL_PASSWORD"),
    "dev_verify": (DEV, "cps_realdev_dev_verify_login", "REALDEV_DEV_VERIFY_SQL_PASSWORD"),
}
BASE = {k:v for k,v in os.environ.items() if k in {"PATH","HOME","LANG","LC_ALL","SSL_CERT_FILE","SSL_CERT_DIR"}}
def require(x,label):
    if not x: raise ValueError(label)
def marker(label):
    print(label+" PASS",flush=True)
def classify(r):
    if r.returncode==0: return "UNEXPECTED_SUCCESS"
    for label,pattern in (
        ("ACCESS_DENIED",rb"AccessDenied|403|Forbidden"),
        ("INVALID_ACCESS_KEY",rb"InvalidAccessKeyId|InvalidToken"),
        ("SIGNATURE_REJECTED",rb"SignatureDoesNotMatch"),
        ("AUTH_REJECTED",rb"Unauthorized|401|AuthenticationFailed"),
        ("NOT_FOUND",rb"NoSuchBucket|404|Not Found"),
        ("ENDPOINT_FAILURE",rb"Could not connect|Connection was closed|Name or service not known|timed out|SSL validation failed"),
        ("INVALID_ARGUMENT",rb"InvalidArgument|InvalidRequest|InvalidAccessKey"),
    ):
        if re.search(pattern,r.stderr,re.I): return label
    return "OTHER_FAILURE"
def call(args, env=None, data=None, timeout=35, denial=None):
    r = subprocess.run(args, env=env or BASE, input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)
    if denial:
        if not (r.returncode != 0 and re.search(denial,r.stderr,re.I) is not None):
            print("DENIAL_DIAGNOSTIC "+classify(r),flush=True)
            raise ValueError("expected denial not observed")
        return b""
    if r.returncode!=0:
        print("COMMAND_DIAGNOSTIC "+classify(r),flush=True)
        raise ValueError("external command failed")
    return r.stdout

def context():
    require(os.environ.get("GITHUB_REPOSITORY")==REPO and os.environ.get("GITHUB_REF")==REF and os.environ.get("GITHUB_EVENT_NAME")=="workflow_dispatch" and os.environ.get("GITHUB_RUN_ATTEMPT")=="1", "runner identity")
    sha=os.environ.get("GITHUB_SHA","")
    require(bool(re.fullmatch(r"[0-9a-f]{40}",sha)) and sha==os.environ.get("EXPECTED_RUNNER_SHA"),"runner commit")
    run=os.environ.get("GITHUB_RUN_ID","")
    require(bool(re.fullmatch(r"[0-9]{1,24}",run)),"run id")
    return run

def pg(role, query, denial=None, host=None, password=None):
    h,u,k=ROLES[role]; pwd=os.environ.get(k,"") if password is None else password
    require(bool(pwd),"missing SQL secret")
    env=BASE | {"PGHOST":host or h,"PGPORT":"5432","PGDATABASE":"cps_asset","PGUSER":u,"PGPASSWORD":pwd,
        "PGSSLMODE":"verify-full","PGSSLROOTCERT":"/etc/ssl/certs/ca-certificates.crt",
        "PGCONNECT_TIMEOUT":"12","PGOPTIONS":"-c statement_timeout=15000","PGGSSENCMODE":"disable"}
    return call(["psql","-X","-qAt","-w","-v","ON_ERROR_STOP=1","-v","VERBOSITY=verbose"],env,query.encode(),denial=denial).decode().strip()

def login(role):
    u=ROLES[role][1]
    r=pg(role,"SELECT current_user||'|'||session_user||'|'||current_database()||'|'||pg_has_role(current_user,'neon_superuser','member')::text;")
    require(r==u+"|"+u+"|cps_asset|false","SQL identity")
    r=pg(role,"\\conninfo\n")
    require(bool(re.search(r"SSL connection.*(?:TLSv1\.[23])",r,re.I)),"client TLS connection")
    marker("SQL_TLS_IDENTITY_"+role.upper())

def payload(run):
    return ("CPS REALDEV credential probe CP62 run "+run+"\n").encode()
def key(run):
    return "homologation/cp62/"+run+"/probe.txt"

def aws(mode,args,denial=None,cross=False):
    raw=json.loads(os.environ["REALDEV_DEV_S3_"+mode+"_JSON"])
    require(set(raw)=={"AWS_ENDPOINT_URL_S3","AWS_ACCESS_KEY_ID","AWS_SECRET_ACCESS_KEY","AWS_REGION"} and raw["AWS_ENDPOINT_URL_S3"]==S3 and raw["AWS_REGION"]=="us-east-1","S3 config pin")
    require(all(isinstance(v,str) and bool(v) for v in raw.values()),"S3 config values")
    target=SYNTH_S3 if cross else S3
    env=BASE | raw | {"AWS_ENDPOINT_URL_S3":target,"AWS_DEFAULT_REGION":"us-east-1","AWS_EC2_METADATA_DISABLED":"true","AWS_MAX_ATTEMPTS":"1","AWS_RETRY_MODE":"standard","AWS_PAGER":"","AWS_SHARED_CREDENTIALS_FILE":"/dev/null"}
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/"config";p.write_text("[default]\ns3 =\n    addressing_style = path\n")
        env["AWS_CONFIG_FILE"]=str(p)
        return call(["aws","--endpoint-url",target,"--region","us-east-1","--no-cli-pager","--cli-connect-timeout","10","--cli-read-timeout","15",*args],env,timeout=35,denial=denial)

def inventory(mode,run):
    r=json.loads(aws(mode,["s3api","list-objects-v2","--bucket",BUCKET,"--prefix",key(run).rsplit("/",1)[0]+"/","--output","json"]))
    require(not r.get("IsTruncated",False),"truncated inventory")
    return {x["Key"]:int(x["Size"]) for x in r.get("Contents",[])}
def signature(run):
    private=bytes.fromhex(os.environ["REALDEV_SIGNING_PKCS8_HEX"])
    require(len(private)==48,"PKCS8 length")
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);p=root/"key.der";p.write_bytes(private);p.chmod(0o600)
        pub=call(["openssl","pkey","-inform","DER","-in",str(p),"-pubout","-outform","DER"])
        require(pub.hex()=="302a300506032b6570032100"+PUB,"signer pin")
        m=root/"msg";m.write_bytes(payload(run))
        sig=call(["openssl","pkeyutl","-sign","-rawin","-keyform","DER","-inkey",str(p),"-in",str(m)])
        require(len(sig)==64,"signature length")
        verify_signature(run,sig.hex())
        with open(os.environ["GITHUB_OUTPUT"],"a") as f:f.write("signature="+sig.hex()+"\n")
    marker("SIGNER_VAULT_PIN")
def verify_signature(run,sig):
    require(bool(re.fullmatch(r"[0-9a-f]{128}",sig)),"signature shape")
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);p=root/"pub.der";p.write_bytes(bytes.fromhex("302a300506032b6570032100"+PUB))
        m=root/"msg";m.write_bytes(payload(run));s=root/"sig";s.write_bytes(bytes.fromhex(sig))
        cmd=["openssl","pkeyutl","-verify","-rawin","-pubin","-keyform","DER","-inkey",str(p),"-in",str(m),"-sigfile",str(s)]
        call(cmd)
        m.write_bytes(payload(run)+b"modified")
        r=subprocess.run(cmd,env=BASE,capture_output=True,timeout=10)
        require(r.returncode!=0,"modified message accepted")
    marker("SIGNATURE_AND_TAMPER_REJECTION")

def main(stage):
    run=context()
    marker("RUNNER_IDENTITY")
    if stage=="authority":
        login("authority")
        pg("authority","SELECT 1 FROM cps_realdev_control.epoch LIMIT 0;",denial=b"42501")
        marker("AUTHORITY_DIRECT_READ_DENIED")
        pg("authority","SELECT 1;",denial=b"password authentication failed",password="cp62-invalid-password-only")
        marker("INVALID_PASSWORD_DENIED")
        signature(run)
    elif stage=="executor":
        login("claim");login("dev_ingest")
        pg("claim","SELECT 1 FROM cps_realdev_control.epoch LIMIT 0;",denial=b"42501")
        pg("dev_ingest","SELECT 1 FROM cps_realdev_dev.archive LIMIT 0;",denial=b"42501")
        require(pg("dev_ingest","SELECT count(*) FROM cps_realdev_dev.run_scope;")=="0","scope not empty")
        pg("dev_ingest","SELECT 1;",denial=b"password authentication failed|role .* does not exist",host=SYNTH_DEV)
        marker("SQL_INGEST_ACL_AND_CROSS_PROJECT_DENIED")
        require(inventory("RW",run)=={},"test prefix not empty")
        marker("S3_OWN_RW_LIST")
        aws("RW",["s3api","list-objects-v2","--bucket","dev-homologation","--prefix","homologation/cp62/"+run+"/","--max-keys","1"],denial=b"AccessDenied|403|Forbidden|InvalidAccessKeyId|InvalidToken|SignatureDoesNotMatch|Unauthorized|401|AuthenticationFailed",cross=True)
        marker("S3_CROSS_PROJECT_DENIED")
        with tempfile.TemporaryDirectory() as d:
            z=Path(d)/"probe";z.write_bytes(payload(run))
            aws("RW",["s3api","put-object","--bucket",BUCKET,"--key",key(run),"--body",str(z)])
        require(inventory("RW",run)=={key(run):len(payload(run))},"RW inventory")
        marker("S3_RW_PUT_LIST")
    elif stage=="verifier":
        login("control_verify");login("dev_verify")
        pg("control_verify","SELECT 1 FROM cps_int54_control.epoch LIMIT 0;",denial=b"42501")
        require(pg("control_verify","SELECT count(*) FROM cps_realdev_control.epoch;")=="0","authority state not empty")
        require(pg("dev_verify","SELECT count(*) FROM cps_realdev_dev.archive;")=="0","archive state not empty")
        marker("SQL_VERIFIER_AND_SYNTHETIC_SCHEMA_DENIED")
        require(inventory("RO",run)=={key(run):len(payload(run))},"RO inventory")
        with tempfile.TemporaryDirectory() as d:
            z=Path(d)/"probe"
            aws("RO",["s3api","get-object","--bucket",BUCKET,"--key",key(run),str(z)])
            require(z.read_bytes()==payload(run),"RO bytes differ")
            aws("RO",["s3api","put-object","--bucket",BUCKET,"--key",key(run)+".negative","--body",str(z)],denial=b"AccessDenied|403|Forbidden")
        require(inventory("RO",run)=={key(run):len(payload(run))},"unexpected negative object")
        marker("S3_RO_ROUNDTRIP_AND_PUT_DENIED")
        verify_signature(run,os.environ["PROBE_SIGNATURE"])
        print("PROBE_SHA256 "+hashlib.sha256(payload(run)).hexdigest(),flush=True)
    else: raise ValueError("unknown stage")
    marker("CP62_"+stage.upper())

if __name__=="__main__":
    try: main(sys.argv[1])
    except Exception as exc:
        # Only fixed exception class; never disclose command, stderr, token, password or key.
        if isinstance(exc,ValueError) and exc.args and isinstance(exc.args[0],str) and re.fullmatch(r"[A-Za-z0-9 _-]{1,80}",exc.args[0]): print("PROBE_FAIL "+exc.args[0],flush=True)
        else: print("PROBE_FAIL "+type(exc).__name__,flush=True)
        sys.exit(1)
