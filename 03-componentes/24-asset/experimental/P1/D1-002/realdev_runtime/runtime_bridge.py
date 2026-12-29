"""Runner-side bridge to the already homologated CP62 fixed-endpoint client.
Candidate: no real acquisition workflow or credential injection is enabled.
"""
import os, re, subprocess, resource, json, sys
from pathlib import Path
import tempfile
import probe
from real_dev_runtime import Storage, Authority, issue, persist, reconcile, finish, vault_sign, read_git_genesis
from real_dev_acquirer import check_scope,check_budget,acquire_candidate
from real_dev_transport import bounded_get_candidate
from source_contract import sha,canonical,validate_eligibility,ContractError

ROOT=Path(__file__).resolve().parent
def require(x,msg):
    if not x:raise ContractError(msg)

def pg(role,q):
    require(role in probe.ROLES,"role")
    return probe.pg(role,q)

def aws(mode,argv):
    # Enforce fixed S3 endpoint and role. No external config/proxy. For GET,
    # cap the child file write size to the exact requested length.
    require(mode in ("RO","RW") and argv[0]=="s3api","S3 mode")
    op=argv[1]
    require(op in ("list-objects-v2","put-object","get-object"),"S3 operation")
    require(argv[argv.index("--bucket")+1]==probe.BUCKET,"bucket")
    require((op!="put-object" or mode=="RW") and (op!="get-object" or mode=="RO"),"S3 role")
    if op!="get-object":return probe.aws(mode,argv)
    data=json.loads(os.environ["REALDEV_DEV_S3_RO_JSON"])
    require(set(data)=={"AWS_ENDPOINT_URL_S3","AWS_ACCESS_KEY_ID","AWS_SECRET_ACCESS_KEY","AWS_REGION"} and
        data["AWS_ENDPOINT_URL_S3"]==probe.S3 and data["AWS_REGION"]=="us-east-1","S3 endpoint")
    range_=argv[argv.index("--range")+1]
    require(re.fullmatch(r"bytes=0-[0-9]{1,9}",range_) is not None,"bounded GET")
    n=int(range_.split("-")[1])+1
    require(n<=268435456,"GET cap")
    env=probe.BASE|data|{"AWS_DEFAULT_REGION":"us-east-1","AWS_EC2_METADATA_DISABLED":"true",
        "AWS_MAX_ATTEMPTS":"1","AWS_RETRY_MODE":"standard","AWS_PAGER":"","AWS_SHARED_CREDENTIALS_FILE":"/dev/null"}
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/"config";p.write_text("[default]\ns3 =\n    addressing_style = path\n")
        env["AWS_CONFIG_FILE"]=str(p)
        # Linux runner only: max generated file size. Never fall back to unbounded GET.
        cmd=["aws","--endpoint-url",probe.S3,"--region","us-east-1","--no-cli-pager",
             "--cli-connect-timeout","10","--cli-read-timeout","15",*argv]
        def cap():resource.setrlimit(resource.RLIMIT_FSIZE,(n,n))
        result=subprocess.run(cmd,env=env,preexec_fn=cap,capture_output=True,timeout=35)
        require(result.returncode==0,"bounded S3 GET failed")
        return result.stdout

def code_digest(root=ROOT):
    inputs=["source_contract.py","real_dev_contract.py","real_dev_acquirer.py","real_dev_transport.py",
            "real_dev_verifier.py","real_dev_runtime.py","runtime_bridge.py","probe.py",
            "lifecycle_candidate.py","production_stages.py","production_ports.py","activation_contract.py","deployment_contract.py","stage_cli.py","production_workflow_candidate.yml","production_workflow_v2.yml","requirements-hosted.lock"]
    return sha(canonical({f:sha((root/f).read_bytes()) for f in inputs}))

def stage_adapter_objects(scope,anchor_root):
    # Explicit construction only. Never invokes market transport.
    require(scope["code_sha"]==code_digest(),"runner source digest")
    check_scope(scope,code_digest())
    read=lambda commit,path:read_git_genesis(anchor_root,commit,path)
    return Authority(pg,read),Storage(pg,aws,scope,"RW"),read

def candidate_main():
    raise ContractError("CONNECTED_PREFLIGHT_REQUIRED_NO_REAL_ENTRY")

if __name__=="__main__":
    try:candidate_main()
    except ContractError:sys.exit("REALDEV_CANDIDATE_DISABLED")
