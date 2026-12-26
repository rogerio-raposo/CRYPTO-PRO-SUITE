"""Synthetic-only roundtrip probe; not a formal data acquisition path.
Use only on the dedicated DEV homologation bucket. Never print signed URLs.
No request is made by import or by tests.
"""
import hashlib
import json
import os
import re
import sys
from urllib.parse import urlsplit, urlunsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler, HTTPSHandler
from urllib.error import HTTPError
import ssl

PAYLOAD = b"CPS ASSET PRO HOM02: SYNTHETIC_ONLY; NO MARKET DATA\n"
PATH_SUFFIX = "/dev-homologation/synthetic/hom02-roundtrip-v1.txt"
LIMIT = 4096

class ProbeError(Exception):
    pass

def require(condition, message):
    if not condition:
        raise ProbeError(message)

def validate_signed_url(value):
    require(isinstance(value, str) and len(value) <= 8192, "missing or oversized URL")
    require(not any(ord(c) < 33 or ord(c) == 127 for c in value), "invalid URL characters")
    try:
        u = urlsplit(value)
        require(u.scheme == "https" and u.port in (None, 443) and not u.username and not u.password and not u.fragment,
                "invalid HTTPS URL")
        require(bool(u.hostname and re.fullmatch(r"[a-z0-9][a-z0-9.-]*\.aws\.neon\.tech", u.hostname)),
                "unexpected Neon hostname")
        require(u.path.endswith(PATH_SUFFIX) and len(u.path.strip("/").split("/")) == 3 and "%" not in u.path,
                "unexpected bucket/object")
        require(bool(u.query), "missing temporary signature")
    except ValueError as e:
        raise ProbeError("malformed URL") from None
    return u

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def https_request(method, url, body=None):
    """Connected adapter only when explicitly called by authorized runner."""
    req = Request(url, data=body, method=method, headers={"Content-Type": "text/plain"} if body is not None else {})
    opener = build_opener(HTTPSHandler(context=ssl.create_default_context()), NoRedirect())
    try:
        with opener.open(req, timeout=15) as response:
            require(response.geturl()==url, "unexpected redirect")
            data=response.read(LIMIT+1)
            require(len(data)<=LIMIT,"response too large")
            return response.status, data
    except HTTPError as e:
        # Never serialize response body, exception URL or signed query.
        return e.code, b""
    except OSError:
        raise ProbeError("HTTPS transport failure") from None

def probe(put_url, get_url, request):
    p=validate_signed_url(put_url);g=validate_signed_url(get_url)
    require((p.scheme,p.netloc,p.path)==(g.scheme,g.netloc,g.path),"URL mismatch")
    require(put_url!=get_url,"distinct signed operations required")
    status,_=request("PUT",put_url,PAYLOAD)
    require(status in (200,201,204),"synthetic PUT failed")
    status,body=request("GET",get_url,None)
    require(status==200 and isinstance(body,bytes) and len(body)<=LIMIT and body==PAYLOAD,"download content mismatch")
    anonymous=urlunsplit((g.scheme,g.netloc,g.path,"",""))
    status,_=request("GET",anonymous,None)
    require(status in (401,403,404),"anonymous access not denied")
    return {"mode":"SYNTHETIC_ONLY","put":"PASS","get":"PASS","anonymous":"DENIED",
            "sha256":hashlib.sha256(body).hexdigest(),"bytes":len(body)}

def main():
    if sys.argv[1:] != ["--connected-synthetic"]:
        print("DISABLED: explicit connected-synthetic invocation required",file=sys.stderr);return 2
    try:
        result=probe(os.environ.get("CPS_HOM02_PUT_URL"),os.environ.get("CPS_HOM02_GET_URL"),https_request)
        print(json.dumps(result,sort_keys=True));return 0
    except (ProbeError,ValueError,TypeError,OSError):
        # Deliberately avoid printing traceback or even raw exception text.
        print("SYNTHETIC_ROUNDTRIP_FAILED; inspect non-secret status privately",file=sys.stderr);return 1

if __name__ == "__main__":
    raise SystemExit(main())
