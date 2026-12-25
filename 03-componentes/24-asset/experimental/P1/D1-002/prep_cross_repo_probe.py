"""Cross-repository full DEV synthetic acquisition/receipt integration test.
Run with both experiment source directories on PYTHONPATH and metadata path.
"""
import tempfile,sys,unittest
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from dev_preparation import RehearsalAuthority,signed,scope_identity,grant_body,rehearsal_dev,dev_plan
from test_source_contract import fixture
from source_contract import bounds,sha,canonical
from dev_receipt_consumer import verify_source_receipt,expected_plan,GateError

def run(eligibility):
    with tempfile.TemporaryDirectory() as temp:
        root=Path(temp)/"artifacts";auth=Path(temp)/"authority";root.mkdir(mode=0o700);auth.mkdir(mode=0o700)
        # Fixed seed strictly for reproducible fixtures; never operational key.
        key=Ed25519PrivateKey.from_private_bytes(bytes(range(32)))
        code="a"*64;identity=scope_identity(code)
        authority=RehearsalAuthority(auth,key,identity,create=True)
        grant=signed(key,grant_body(identity,"c"*32,authority.genesis,100,200))
        calls=[]
        def transport(url,limit):
            calls.append(url);a,_,y,m=url.removesuffix(".CHECKSUM").rsplit("/",1)[1].removesuffix(".zip").split("-");month=y+"-"+m
            z,c=fixture(a,month,[bounds(month)[0]])
            return 200,url,c if url.endswith(".CHECKSUM") else z
        result=rehearsal_dev(authority=authority,grant=grant,root=root,eligibility=eligibility,transport=transport,code_id=code,now=lambda:150)
        assert dev_plan()==expected_plan()
        kwargs=dict(public_key=key.public_key(),authority_head=authority.read()["head"],code_sha256=code)
        verified=verify_source_receipt(result["directory"],**kwargs)
        assert verified["archive_count"]==124 and len(calls)==248
        def deny(call):
            try:call()
            except (GateError,OSError):return
            raise AssertionError("unexpected acceptance")
        deny(lambda:verify_source_receipt(result["directory"],**(kwargs|{"authority_head":"0"*64})))
        deny(lambda:verify_source_receipt(result["directory"],**(kwargs|{"public_key":Ed25519PrivateKey.generate().public_key()})))
        deny(lambda:verify_source_receipt(result["directory"],**(kwargs|{"code_sha256":"b"*64})))
        manifest=result["directory"]/"manifest.json";raw=manifest.read_bytes()
        manifest.write_bytes(raw+b" ")
        deny(lambda:verify_source_receipt(result["directory"],**kwargs))
        manifest.write_bytes(raw)
        p=result["directory"]/result["manifest"]["archives"][0]["filename"];raw=p.read_bytes()
        p.write_bytes(raw+b"x");deny(lambda:verify_source_receipt(result["directory"],**kwargs));p.write_bytes(raw)
        extra=result["directory"]/"unexpected";extra.write_bytes(b"extra");deny(lambda:verify_source_receipt(result["directory"],**kwargs));extra.unlink()
        assert verified==verify_source_receipt(result["directory"],**kwargs)
        return verified|{"simulated_requests":len(calls),"receipt_head":authority.read()["head"],"adversarial_checks":6}

if __name__=="__main__":
    import json
    print(json.dumps(run(Path(sys.argv[1]).read_bytes()),sort_keys=True))
