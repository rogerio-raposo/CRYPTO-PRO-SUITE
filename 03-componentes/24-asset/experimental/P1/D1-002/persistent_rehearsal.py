"""Durable OFFLINE_REHEARSAL ledger using SQLite transactions + HMAC.
The caller supplies a separate test key and trusted external head. This is
not a production identity provider, approval authority, or formal access.
"""
import sqlite3,hmac,hashlib,json
from pathlib import Path
from phase_control_d1002 import Rehearsal,GateError,valid_hash,digest,canonical,EXPERIMENT

class PersistentRehearsal:
    def __init__(self,path,*,key,code_sha256,fixture_sha256,trusted_receipts,create=False):
        if not isinstance(key,bytes) or len(key)<32 or not all(valid_hash(v) for v in (code_sha256,fixture_sha256,*trusted_receipts.values())):raise GateError("invalid test trust anchor")
        self.path=Path(path);self.key=key
        self.identity={"experiment":EXPERIMENT,"mode":"OFFLINE_REHEARSAL","code":code_sha256,"fixture":fixture_sha256,"trusted_receipts":dict(trusted_receipts)}
        if create:
            if self.path.exists():raise GateError("ledger already exists")
            # Exclusive reservation, then initialize; a crash leaves a
            # non-reusable incomplete file, never a silently reset ledger.
            import os
            fd=os.open(self.path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
            with self._connect() as db:
                db.execute("BEGIN IMMEDIATE")
                db.execute("CREATE TABLE identity(body TEXT NOT NULL, mac TEXT NOT NULL)")
                db.execute("CREATE TABLE journal(seq INTEGER PRIMARY KEY, body TEXT NOT NULL, sha TEXT NOT NULL UNIQUE, mac TEXT NOT NULL)")
                db.execute("INSERT INTO identity VALUES(?,?)",(canonical(self.identity).decode(),self._mac(self.identity)))
                db.commit()
        elif not self.path.is_file():raise GateError("missing ledger; explicit creation required")
    def _connect(self):
        return sqlite3.connect(self.path,timeout=10,isolation_level=None)
    def _mac(self,obj):return hmac.new(self.key,canonical(obj),hashlib.sha256).hexdigest()
    def _read(self,db,expected_head):
        try:rows=db.execute("SELECT body,mac FROM identity").fetchall()
        except sqlite3.DatabaseError as e:raise GateError("invalid ledger") from e
        if len(rows)!=1:raise GateError("identity missing or duplicate")
        body,mac=rows[0];identity=json.loads(body)
        if identity!=self.identity or not hmac.compare_digest(mac,self._mac(identity)):raise GateError("ledger identity or authentication mismatch")
        head=digest(identity);m=Rehearsal(code_sha256=identity["code"],fixture_sha256=identity["fixture"],trusted_receipts=identity["trusted_receipts"])
        seq=0
        for n,raw,sha,tag in db.execute("SELECT seq,body,sha,mac FROM journal ORDER BY seq"):
            obj=json.loads(raw);seq+=1
            if n!=seq or obj.get("seq")!=seq or obj.get("previous")!=head or digest(obj)!=sha or not hmac.compare_digest(tag,self._mac(obj)):raise GateError("journal authentication/chain mismatch")
            self._apply(m,obj["action"],obj["payload"]);head=sha
        if not valid_hash(expected_head) or head!=expected_head:raise GateError("external head mismatch; stale, rollback or concurrent writer")
        return m,seq,head
    @property
    def genesis(self):return digest(self.identity)
    @staticmethod
    def _apply(m,action,p):
        if action=="BEGIN":return m.begin(p["phase"],p["manifest"],p["receipt"],dev_lock=p.get("dev_lock"),val_lock=p.get("val_lock"))
        if action=="FINISH":return m.finish(p["phase"],result_sha256=p["result_sha256"],phase_lock=p.get("phase_lock"))
        raise GateError("invalid ledger event")
    def transact(self,action,payload,*,expected_head):
        # All verification, state transition and append occur in one write
        # transaction; no loader callback can fire here.
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                machine,seq,head=self._read(db,expected_head)
                result=self._apply(machine,action,payload)
                event={"seq":seq+1,"previous":head,"action":action,"payload":payload}
                new=digest(event)
                db.execute("INSERT INTO journal VALUES(?,?,?,?)",(seq+1,canonical(event).decode(),new,self._mac(event)))
                db.commit()
                return {"head":new,"status":"REHEARSAL_ONLY","result":result}
            except BaseException:
                db.rollback();raise
    def inspect(self,*,expected_head):
        with self._connect() as db:
            db.execute("BEGIN")
            try:
                m,seq,head=self._read(db,expected_head)
                return {"head":head,"events":seq,"started":m.started,"completed":m.completed,"locks":m.locks}
            finally:db.rollback()
