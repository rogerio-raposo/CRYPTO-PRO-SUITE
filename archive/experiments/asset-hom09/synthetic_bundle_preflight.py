"""HOM09 offline synthetic bundle preflight; not a database backup implementation."""
import copy
import hashlib
import io
import json
import pathlib
import subprocess
import sys
import tempfile
import zipfile

HEAD = "f804c9560df8b40b0bd35ee7396d1539a166a169bef08a9a35bf971021c40281"
PUB = "1f46f0fe7b5f0b87324d118ef7edf0a7508b420cc78349cdb4e8abe6ffa41334"
GENESIS = "60dc8c0c51e05f21ba100114fbc43f969b5b515323600945cc5b968fbdc318a6"
CAP = 1024 * 1024
FILES = {"postgres/control.fixture", "postgres/dev.fixture", "objects/dev/sample.bin", "ledger/public-receipts.json"}

def check(ok):
    if not ok:
        raise ValueError("invalid synthetic recovery bundle")

def canon(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False).encode()

def digest(data):
    return hashlib.sha256(data).hexdigest()

def manifest(files, head=HEAD):
    return canon({"schema": "HOM09_SYNTHETIC_V1", "authorization": False, "head": head,
                  "files": {k: {"sha256": digest(v), "bytes": len(v)} for k, v in files.items()}})

def bundle(files, m, extra=None):
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest.json", m)
        for k, v in files.items():
            z.writestr(k, v)
        if extra:
            z.writestr(*extra)
    return output.getvalue()

def verify_chain(raw):
    receipts = json.loads(raw)
    check(isinstance(receipts, list) and len(receipts) == 2 and canon(receipts) == raw)
    prior, ids = GENESIS, set()
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d)
        (p / "pub").write_bytes(bytes.fromhex("302a300506032b6570032100" + PUB))
        for seq, rec in enumerate(receipts, 1):
            check(set(rec) == {"body", "signature"})
            b = rec["body"]
            rid = b["run_id"]
            check(isinstance(rid, str) and rid.isdecimal() and rid not in ids)
            check(b == {"authorization": False, "epoch": "CPS-HOM06-SYNTHETIC-20261228",
                        "mode": "SYNTHETIC_ONLY", "purpose": "ATTESTATION_NOT_GRANT",
                        "sequence": seq, "previous_head": prior, "run_id": rid}
                  and b["authorization"] is False and type(b["sequence"]) is int)
            (p / "body").write_bytes(canon(b))
            (p / "sig").write_bytes(bytes.fromhex(rec["signature"]))
            check(subprocess.run(["openssl","pkeyutl","-verify","-pubin","-keyform","DER","-inkey",
                                  p/"pub","-rawin","-in",p/"body","-sigfile",p/"sig"],
                                 capture_output=True).returncode == 0)
            prior = digest(canon(rec))
            ids.add(rid)
    check(prior == HEAD)

def verify(raw, expected_manifest):
    check(len(raw) <= CAP)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        entries = z.infolist()
        names = [i.filename for i in entries]
        check(len(names) == len(set(names)) and set(names) == FILES | {"manifest.json"})
        check(sum(i.file_size for i in entries) <= CAP)
        mraw = z.read("manifest.json")
        check(digest(mraw) == expected_manifest)
        m = json.loads(mraw)
        files = {k:z.read(k) for k in FILES}
        check(mraw == manifest(files) and m["authorization"] is False)
        verify_chain(files["ledger/public-receipts.json"])
        return files

def main(path):
    e = json.loads(pathlib.Path(path).read_text())
    files = {"postgres/control.fixture": b"SYNTHETIC SQL EXPORT PLACEHOLDER; NOT A PG_DUMP\n",
             "postgres/dev.fixture": b"SYNTHETIC SQL EXPORT PLACEHOLDER; NOT A PG_DUMP\n",
             "objects/dev/sample.bin": b"not market data\x00\x01",
             "ledger/public-receipts.json": canon([e["seed"]["receipt"], e["candidates"]["a"]["receipt"]])}
    m = manifest(files); pin = digest(m)
    assert verify(bundle(files, m), pin) == files
    print("BUNDLE_ROUNDTRIP_AND_PINNED_SIGNATURE_PASS")
    mutated = dict(files); mutated["objects/dev/sample.bin"] = b"modified"
    missing = dict(files); missing.pop("postgres/dev.fixture")
    other = copy.deepcopy(files); other["ledger/public-receipts.json"] = canon([e["seed"]["receipt"],e["candidates"]["b"]["receipt"]])
    large = dict(files); large["objects/dev/sample.bin"] = b"a" * (CAP+1)
    wrong_head = manifest(files, "00"*32)
    cases = [
        ("tampered object", bundle(mutated,m),pin),
        ("missing member",bundle(missing,m),pin),
        ("untrusted manifest rehash",bundle(mutated,manifest(mutated)),pin),
        ("traversal member",bundle(files,m,("../escape",b"x")),pin),
        ("extra member",bundle(files,m,("unexpected",b"x")),pin),
        ("oversized expansion",bundle(large,manifest(large)),digest(manifest(large))),
        ("wrong signed sibling",bundle(other,manifest(other)),digest(manifest(other))),
        ("wrong declared head",bundle(files,wrong_head),digest(wrong_head)),
    ]
    for name, raw, trusted in cases:
        try:
            verify(raw,trusted)
        except (ValueError,KeyError,TypeError,zipfile.BadZipFile):
            print(name + " REJECTED")
        else:
            raise AssertionError(name)
    print("SYNTHETIC_PREFLIGHT_PASS")

if __name__ == "__main__":
    main(sys.argv[1])
