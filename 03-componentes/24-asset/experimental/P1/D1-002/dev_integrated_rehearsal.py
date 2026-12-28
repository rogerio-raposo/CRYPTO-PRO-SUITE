"""Stage 55: isolated local synthetic DEV integration, never market execution.

The authority subprocess, executor and Git publisher use the same local OS uid.
This is a protocol/real Git CAS rehearsal, NOT connected role isolation.
The only transport is an in-process artificial fixture.
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import threading
from pathlib import Path
from cryptography import __version__ as crypto_version
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from dev_preparation import (
    RehearsalAuthority, signed, verify, scope_identity, grant_body, rehearsal_dev,
    dev_plan, formal_dev, private_dir, require, write_once,
)
from source_contract import canonical, sha, bounds, ContractError
from test_source_contract import fixture
from dev_receipt_consumer import verify_source_receipt
from transport_contract import formal_https_transport

SUITE_COMMIT = "796eaa897ca9223e4c9190b28663e42c40bcaec1"
FEED_COMMIT = "10ee2f2e20b01c374968af61f237800ed1c128ae"
REF = "refs/heads/synthetic-head"
NOW = 150  # synthetic clock
GENESIS_RUN = "c" * 32

def code_identity(root):
    # Bind actual local source bytes, not a fictitious digest. Pin commits for
    # baseline evidence; deployment must verify every dependency separately.
    files = {}
    for directory in ("code", "legacy", "datafeed_002"):
        for p in sorted((root / directory).rglob("*.py")):
            files[str(p.relative_to(root))] = sha(p.read_bytes())
    files["datafeed_002/eligibility_metadata.json"] = sha(
        (root / "datafeed_002/eligibility_metadata.json").read_bytes()
    )
    return sha(canonical({"suite_baseline": SUITE_COMMIT, "feed_baseline": FEED_COMMIT,
                          "python": sys.version.split()[0], "cryptography": crypto_version,
                          "sources": files}))

class PublicOnly:
    def __init__(self, public_hex):
        self.public = Ed25519PublicKey.from_public_bytes(bytes.fromhex(public_hex))
    def public_key(self):
        return self.public

def authority_service(root, request):
    """Subprocess endpoint; a separate process holds the signing key.
    SQLite belongs to that process; no network or operational grant routes.
    """
    root = private_dir(root)
    identity = request["identity"]
    action = request["action"]
    keypath = root / "fixture-key"
    identity_path = root / "identity.json"
    if action == "initialize":
        # Ephemeral key, never printed or put in a repository.
        key = Ed25519PrivateKey.generate()
        write_once(identity_path, canonical(identity))
        write_once(keypath, key.private_bytes_raw())
        authority = RehearsalAuthority(root, key, identity, create=True)
        return {"genesis": authority.genesis, "public": key.public_key().public_bytes(
            Encoding.Raw, PublicFormat.Raw).hex()}
    require(identity_path.read_bytes() == canonical(identity), "authority identity mismatch")
    key = Ed25519PrivateKey.from_private_bytes(keypath.read_bytes())
    authority = RehearsalAuthority(root, key, identity)
    if action == "issue":
        row = authority.read()
        require(row["status"] == "READY", "consumed authority")
        return signed(key, grant_body(identity, GENESIS_RUN, row["head"], 100, 200))
    if action == "claim":
        return authority.claim(request["grant"], now=request["now"])
    if action == "finish":
        require(type(request["now"]) is int and 100 <= request["now"] < 200, "completion expired")
        require(isinstance(request["manifest"], str) and len(request["manifest"]) == 64 and
                all(c in "0123456789abcdef" for c in request["manifest"]), "manifest hash")
        return authority.finish(request["run"], request["head"], request["manifest"], now=request["now"])
    if action == "read":
        return authority.read()
    raise ContractError("unknown synthetic authority operation")

class AuthorityClient:
    def __init__(self, root, identity):
        self.root = root
        self.identity = identity
        init = self.call("initialize")
        self.genesis = init["genesis"]
        self.public_hex = init["public"]
        self.key = PublicOnly(self.public_hex)
    def call(self, action, **args):
        proc = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--authority", str(self.root)],
                              input=canonical({"action": action, "identity": self.identity}|args),
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20)
        require(proc.returncode == 0, "authority rejected action")
        return json.loads(proc.stdout)
    def claim(self, envelope, *, now):
        return self.call("claim", grant=envelope, now=now)
    def finish(self, run, head, manifest_sha, *, now):
        return self.call("finish", run=run, head=head, manifest=manifest_sha, now=now)
    def read(self):
        return self.call("read")

class GitAnchor:
    """Actual local Git object graph, no remote and no force publication."""
    def __init__(self, root, genesis):
        self.root = root
        self.git("init", "--bare", "-q")
        self.git("config", "user.name", "synthetic fixture")
        self.git("config", "user.email", "fixture@example.invalid")
        self.seed = self.candidate(genesis)
        self.git("update-ref", REF, self.seed, "0"*40)
    def git(self, *args, data=None):
        return subprocess.run(["git", "--git-dir", str(self.root), *args], input=data,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              check=True, timeout=10).stdout.decode().strip()
    def candidate(self, body, parent=None):
        blob = self.git("hash-object", "-w", "--stdin", data=canonical(body))
        tree = self.git("mktree", data=f"100644 blob {blob}\tanchor.json\n".encode())
        return self.git("commit-tree", tree, *(["-p", parent] if parent else []), "-m", "synthetic only")
    def current(self):
        return self.git("rev-parse", REF)
    def read(self):
        return json.loads(self.git("show", f"{REF}:anchor.json"))
    def publish(self, candidate, expected):
        # Git update-ref enforces expected-old CAS, but is not itself a
        # fast-forward guard. Require direct parent independently.
        require(self.git("rev-list", "--parents", "-n", "1", candidate).split() ==
                [candidate, expected], "not direct successor")
        self.git("update-ref", REF, candidate, expected)

class Rehearsal:
    def __init__(self, root, code, eligibility):
        self.code, self.eligibility = code, eligibility
        self.artifacts = root / "artifacts"
        auth = root / "authority"
        self.artifacts.mkdir(mode=0o700); auth.mkdir(mode=0o700)
        self.authority = AuthorityClient(auth, scope_identity(code))
        self.seed_body = {"authorization": False, "mode": "SYNTHETIC_ONLY",
                         "state": "GENESIS", "head": self.authority.genesis,
                         "public_key": self.authority.public_hex, "identity": self.authority.identity}
        self.anchor = GitAnchor(root / "git", self.seed_body)
        self.grant = self.authority.call("issue")
        self.calls = []
        self.allowed = {p["url"] for p in dev_plan()}
    def transport(self, url, limit):
        self.calls.append(url)
        base = url.removesuffix(".CHECKSUM")
        require(base in self.allowed, "fixture outside frozen DEV plan")
        asset, _, year, month = base.rsplit("/", 1)[1].removesuffix(".zip").split("-")
        z, c = fixture(asset, year+"-"+month, [bounds(year+"-"+month)[0]])
        return 200, url, c if url.endswith(".CHECKSUM") else z
    def acquire(self, grant=None, transport=None):
        require(self.anchor.current() == self.anchor.seed and self.anchor.read() == self.seed_body,
                "external genesis mismatch")
        return rehearsal_dev(authority=self.authority, grant=grant or self.grant,
            root=self.artifacts, eligibility=self.eligibility, transport=transport or self.transport,
            code_id=self.code, now=lambda: NOW)
    def desired_anchor(self, directory):
        record = self.authority.read()
        require(record["status"] == "COMPLETE", "no terminal authority record")
        public = Ed25519PublicKey.from_public_bytes(bytes.fromhex(self.seed_body["public_key"]))
        v = verify_source_receipt(directory, public_key=public,
                                  authority_head=record["head"], code_sha256=self.code)
        require(record["run_id"] == directory.name and
                record["receipt"] == json.loads((directory/"receipt.json").read_bytes()),
                "authority/artifact binding")
        body = {"authorization": False, "mode": "SYNTHETIC_ONLY", "state": "COMPLETE",
                "run": directory.name, "identity": self.authority.identity,
                "previous_head": self.authority.genesis,
                "public_key": self.seed_body["public_key"], "head": record["head"],
                "manifest_sha256": v["manifest_sha256"]}
        return body
    def publish(self, directory):
        require(self.anchor.current() == self.anchor.seed and self.anchor.read() == self.seed_body,
                "external head already advanced or changed")
        body = self.desired_anchor(directory)
        new = self.anchor.candidate(body, self.anchor.seed)
        self.anchor.publish(new, self.anchor.seed)
    def reconcile(self, directory):
        # Read-only: never publishes/reissues/retries on interruption.
        require(self.anchor.current() != self.anchor.seed, "terminal publication missing; quarantine")
        pub = self.anchor.read()
        require(pub == self.desired_anchor(directory), "head mismatch; quarantine")
        require(self.anchor.git("rev-list","--parents","-n","1",self.anchor.current()).split() ==
                [self.anchor.current(), self.anchor.seed], "unexpected Git ancestry")
        return verify_source_receipt(directory,
            public_key=Ed25519PublicKey.from_public_bytes(bytes.fromhex(self.seed_body["public_key"])),
            authority_head=pub["head"], code_sha256=self.code)

def run(root):
    code = code_identity(root)
    eligibility = (root/"datafeed_002/eligibility_metadata.json").read_bytes()
    outcomes = {}
    def rejected(name, fn):
        try: fn()
        except (ValueError, RuntimeError, OSError, subprocess.SubprocessError):
            outcomes[name] = "REJECTED"
            return
        raise AssertionError("accepted: "+name)
    with tempfile.TemporaryDirectory() as temp:
        base = Path(temp)
        def new(name):
            p = base/name; p.mkdir(mode=0o700)
            return Rehearsal(p, code, eligibility)
        x = new("positive")
        bad = json.loads(canonical(x.grant)); bad["body"]["phase"] = "VAL"
        rejected("modified_phase_before_transport", lambda: x.acquire(bad))
        assert x.calls == [] and x.authority.read()["status"] == "READY"
        bad = json.loads(canonical(x.grant)); bad["body"]["phase"] = "HOLDOUT"
        rejected("holdout_before_transport", lambda: x.acquire(bad))
        assert x.calls == []
        bad = json.loads(canonical(x.grant)); bad["body"]["code_sha256"] = "0"*64
        rejected("wrong_code_before_transport", lambda:x.acquire(bad))
        assert x.calls == []
        result = x.acquire(); d = result["directory"]
        assert len(x.calls) == 248 and len(set(x.calls)) == 248
        rejected("completed_but_unpublished", lambda:x.reconcile(d))
        rejected("consumed_grant_replay_before_publication", x.acquire)
        assert len(x.calls) == 248
        # Candidate cannot publish when storage is corrupt.
        obj = d/result["manifest"]["archives"][0]["filename"]
        orig = obj.read_bytes(); obj.write_bytes(orig+b"tampered")
        rejected("tampered_object_before_publication", lambda:x.publish(d))
        assert x.anchor.current() == x.anchor.seed
        obj.write_bytes(orig)
        x.publish(d); positive = x.reconcile(d)
        assert positive["archive_count"] == 124
        rejected("reissue_after_completion", lambda:x.authority.call("issue"))
        rejected("replay_after_publication", x.acquire)
        rejected("republish", lambda:x.publish(d))
        # Compare-and-swap between two siblings; stale lease and rollback rejected.
        loser = x.anchor.candidate(x.anchor.read()|{"head":"f"*64}, x.anchor.seed)
        rejected("stale_cas", lambda:x.anchor.publish(loser, x.anchor.seed))
        rejected("nonfastforward", lambda:x.anchor.publish(x.anchor.seed, x.anchor.current()))
        assert x.reconcile(d) == positive
        # A lost response after successful CAS is reconciled read-only.
        assert x.reconcile(d) == positive
        outcomes["lost_publication_ack_read_only_reconciliation"] = "PASS"
        # A terminal mismatch, even a direct child placed by the trusted local
        # owner, fails independent reconciliation.
        fork = x.anchor.candidate(x.anchor.read()|{"head":"f"*64}, x.anchor.current())
        x.anchor.publish(fork, x.anchor.current())
        rejected("external_head_mismatch", lambda:x.reconcile(d))
        y = new("interrupted")
        def broken(url, limit):
            y.calls.append(url)
            raise RuntimeError("simulated interrupted transport")
        rejected("transport_interrupted_after_claim", lambda:y.acquire(transport=broken))
        assert y.authority.read()["status"]=="CLAIMED" and len(y.calls)==1
        rejected("consumed_grant_after_interruption", y.acquire)
        assert len(y.calls)==1 and y.anchor.current()==y.anchor.seed
        rejected("pending_directory_reconcile", lambda:y.reconcile(y.artifacts/(GENESIS_RUN+".pending")))
        state = y.authority.read()
        rejected("expired_completion", lambda:y.authority.finish(GENESIS_RUN,state["head"],"b"*64,now=200))
        assert y.authority.read()["status"]=="CLAIMED"
        w = new("missing_artifact")
        missing = w.acquire()["directory"]
        missing.rename(w.artifacts/(GENESIS_RUN+".pending"))
        rejected("terminal_missing_artifacts", lambda:w.publish(missing))
        rejected("terminal_missing_artifacts_replay", w.acquire)
        assert w.anchor.current()==w.anchor.seed and len(w.calls)==248
        z = new("concurrent")
        barrier = threading.Barrier(2); winners=[]
        def claim():
            barrier.wait()
            try: z.authority.claim(z.grant, now=NOW); winners.append(True)
            except ContractError: winners.append(False)
        threads=[threading.Thread(target=claim) for _ in range(2)]
        for t in threads:t.start()
        for t in threads:t.join()
        assert sorted(winners)==[False,True] and z.authority.read()["status"]=="CLAIMED"
        outcomes["concurrent_claim_exactly_one"] = "PASS"
        original = z.authority.identity
        z.authority.identity = original|{"phase":"VAL"}
        rejected("authority_identity_mismatch", z.authority.read)
        z.authority.identity = original
        rejected("formal_dev_hard_disabled", formal_dev)
        rejected("formal_https_hard_disabled", lambda:formal_https_transport(dev_plan()[0]["url"],20*1024*1024))
        return {"status":"LOCAL_SYNTHETIC_INTEGRATION_PASS", "source_identity":code,
                "positive":positive,"positive_fixture_requests":248,"total_transport_calls":len(x.calls)+len(y.calls)+len(w.calls),"negative_checks":sum(v=="REJECTED" for v in outcomes.values()),
                "checks":outcomes, "market_requests":0, "connected_role_isolation":"NOT_TESTED",
                "formal_access":"DISABLED"}

if __name__ == "__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--authority":
        try: print(json.dumps(authority_service(Path(sys.argv[2]),json.load(sys.stdin)),sort_keys=True))
        except Exception: sys.exit(1)
    else:
        print(json.dumps(run(Path(sys.argv[1]).resolve()),sort_keys=True))
