"""Narrow candidate for the CP64 hosted AWS CLI read-only bridge.

No default client construction, no secret lookup, no network upon import.
Only the authorized hosted entry may supply the RO secret and measured binary.
The adapter cannot list, write, delete, fetch arbitrary keys, or retry.
"""
import json
import os
import re
import resource
import subprocess
import tempfile
from pathlib import Path
from dev_preflight_candidate import MANIFEST_KEY, MANIFEST_CAP
from dev_runtime_candidate import BUCKET, PREPARED, real_input_inventory
from dev_analytical_candidate import require, MAX_GZIP

ENDPOINT='https://br-sweet-star-bmy4pcjp.storage.c-18.us-east-1.aws.neon.tech'

def bind_readonly(decision, credential, aws_binary, *, invoke=subprocess.run):
    """Credential passed from existing verifier environment after approval.
    No read or network on binding; inject invoke in offline tests.
    """
    _,_,allowed=real_input_inventory(decision)
    require(len(allowed)==64 and all(k.startswith(PREPARED) and 0<n<=MAX_GZIP
                                    for k,n in allowed.items()),'exact input roster')
    allowed=allowed|{MANIFEST_KEY:MANIFEST_CAP}
    require(type(credential) is dict and set(credential)==
            {'AWS_ENDPOINT_URL_S3','AWS_ACCESS_KEY_ID','AWS_SECRET_ACCESS_KEY','AWS_REGION'} and
            credential['AWS_ENDPOINT_URL_S3']==ENDPOINT and credential['AWS_REGION']=='us-east-1' and
            all(type(v) is str and 0<len(v)<=4096 for v in credential.values()),'read-only credential shape')
    binary=Path(aws_binary)
    require(binary.is_absolute() and binary.is_file() and os.access(binary,os.X_OK),'measured CLI path')
    def get(mode,argv):
        require(mode=='RO' and type(argv) is list and len(argv)==11 and
                argv[:5]==['s3api','get-object','--bucket',BUCKET,'--key'] and
                argv[6]=='--range' and argv[9:]==['--output','json'],'GET only')
        key,rng,target=argv[5],argv[7],Path(argv[8])
        require(key in allowed and rng==f'bytes=0-{allowed[key]-1}' and
                target.is_absolute() and not target.exists() and not target.is_symlink() and
                target.parent.is_dir() and not target.parent.is_symlink(),
                'exact object/range target')
        n=allowed[key]
        with tempfile.TemporaryDirectory() as tmp:
            cfg=Path(tmp)/'config';cfg.write_text('[default]\ns3 =\n    addressing_style = path\n')
            env={k:os.environ[k] for k in ('PATH','LANG','LC_ALL','SSL_CERT_FILE','SSL_CERT_DIR') if k in os.environ}
            env.update(credential|{'HOME':tmp,'AWS_DEFAULT_REGION':'us-east-1',
                'AWS_EC2_METADATA_DISABLED':'true','AWS_MAX_ATTEMPTS':'1','AWS_RETRY_MODE':'standard',
                'AWS_PAGER':'','AWS_SHARED_CREDENTIALS_FILE':'/dev/null','AWS_CONFIG_FILE':str(cfg)})
            cmd=[str(binary),'--endpoint-url',ENDPOINT,'--region','us-east-1','--no-cli-pager',
                 '--cli-connect-timeout','10','--cli-read-timeout','15',*argv]
            def cap():resource.setrlimit(resource.RLIMIT_FSIZE,(n,n))
            r=invoke(cmd,env=env,preexec_fn=cap,capture_output=True,timeout=35)
            require(r.returncode==0 and len(r.stdout)<=65536,'bounded GET failed')
            # No printing provider stderr, credentials, raw objects or command.
            return r.stdout
    return get
