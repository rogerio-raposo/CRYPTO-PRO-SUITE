"""Connected GitHub GET probe, using CP65 synthetic marker receipt only.
No SQL/S3/market access, no write permissions or production environment.
"""
import os,base64
import production_ports as ports
import hosted_rehearsal as hosted
from source_contract import sha
from real_dev_contract import require
COMMIT="2f2ab64c86a7e53afd746619eaab44f5b41d3ffd"
PATH="real-dev/preflight/52519052622.json"
DIGEST="cadba1b3a75f8cfd8581fbfb76ab2a6cc0c65ea707a70f89432fd45d2e45d1ab"
def verify(request):
    r=request("GET",ports.ROOT+"/contents/"+PATH+"?ref="+COMMIT,None)
    require(r.get("type")=="file" and r.get("path")==PATH and r.get("encoding")=="base64" and type(r.get("size")) is int and 0<r["size"]<=16384,"probe metadata")
    raw=base64.b64decode("".join(r["content"].splitlines()),validate=True)
    require(len(raw)==r["size"] and sha(raw)==DIGEST,"probe exact bytes")
    return DIGEST
if __name__=="__main__":
    try:
        hosted.identity(os.environ)
        print("DIRECT_GITHUB_READ_ONLY_CP65_RECEIPT_PASS",verify(lambda m,p,b:ports.github_request(m,p,b,os.environ["GH_READ_TOKEN"])))
    except Exception as e:
        print("PROBE_DENIED",type(e).__name__);raise SystemExit(1)
