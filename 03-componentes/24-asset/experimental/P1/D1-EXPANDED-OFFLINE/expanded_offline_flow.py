"""One-shot expanded DEV rehearsal. MOCK roles only; actual ports remain disabled.
Reuse CP129's canonical signature verification and fixture ledger.
"""
import json,re,sqlite3
from pathlib import Path
from hashlib import sha256
from expanded_scope import EXPERIMENT,manifest,validate_manifest,scope
from expanded_preparation import compose,_admitted_rows
from expanded_executor import result,verify_cell
from expanded_source import canonical
from phase_control_d1002 import digest
from dev_analytical_candidate import FixtureLedger,decode
from dev_formal_flow_candidate import verify_signed_receipt
from dev_runtime_candidate import MAX_OBJECT
from synthetic_gate import read_spec,SPEC_SHA

NAMESPACE='EXPANDED-CP167-SYNTHETIC-ONLY-NOT-RESULT'
def hash_ok(s):return isinstance(s,str) and bool(re.fullmatch('[0-9a-f]{64}',s)) and s!='0'*64

def authorization(run_id,scope_manifest,receipt_pin,adjudication_pin,cap,expiry):
    if not isinstance(run_id,str) or not re.fullmatch('FIXTURE-[0-9a-f]{32}',run_id):raise ValueError('fixture run id')
    if not hash_ok(receipt_pin) or not hash_ok(adjudication_pin) or type(cap)!=int or not 0<cap<=MAX_OBJECT or type(expiry)!=int:raise ValueError('bad grant limits')
    return dict(kind='MOCK_OFFLINE_GRANT',experiment=EXPERIMENT,mode='SYNTHETIC_ONLY',phase='DEV',
                namespace=NAMESPACE,formal_execution_authorized=False,candidate_lock=None,run_id=run_id,
                scope_manifest_sha256=scope_manifest['sha256'],receipt_sha256=receipt_pin,
                adjudication_sha256=adjudication_pin,max_output_bytes=cap,expires_at=expiry)

def adjudication_body(receipt,cells):
    return dict(kind='MOCK_DATA_ADMISSIBILITY_ONLY',experiment=EXPERIMENT,mode='SYNTHETIC_ONLY',phase='DEV',
                formal_execution_authorized=False,namespace=NAMESPACE,receipt_sha256=receipt['receipt_sha256'],
                disposition='ADMISSIBLE_COMPLETE_BUCKETS_ONLY',
                gaps=[dict(asset=a,block=b,missing_native=list(x['manifest']['missing_native_open_times_us']),
                           manifest_sha256=x['manifest']['manifest_sha256']) for (a,b),x in sorted(cells.items())])

def admit_adjudicated(receipt,cells,expected_pin,raw,doc_pin,public):
    if receipt.get('receipt_sha256')!=expected_pin or receipt!=compose(cells):raise ValueError('preparation receipt mismatch')
    # Every gap, including prefix, is pinned. No approval inferred from receipt.
    expected=adjudication_body(receipt,cells)
    verify_signed_receipt(raw,doc_pin,expected,public)
    admitted=_admitted_rows(receipt,cells)
    for k,v in admitted.items():verify_cell(k,v)
    return admitted

def package(run,doc,cap):
    body=canonical(doc);result_pin=doc['result_sha256']
    if (doc.get('experiment')!=EXPERIMENT or doc.get('mode')!='SYNTHETIC_ONLY' or doc.get('phase')!='DEV'
        or doc.get('formal_execution_authorized') is not False or doc.get('candidate_lock') is not None
        or doc.get('admission',{}).get('run_id')!=run or result_pin!=digest({k:v for k,v in doc.items() if k!='result_sha256'})):
        raise ValueError('result identity')
    meta=dict(namespace=NAMESPACE,run_id=run,stage='SYNTHETIC_EVIDENCE',result_sha256=result_pin,body_sha256=sha256(body).hexdigest(),bytes=len(body))
    raw=canonical(meta)
    if type(cap)!=int or not 0<cap<=MAX_OBJECT or len(raw)+len(body)>cap:raise ValueError('bounded package')
    return meta,body,sha256(raw).hexdigest()

class MockOutput:
    """Local SQLite only. Independent readback can use a new instance; no upsert."""
    def __init__(self,path):
        self.path=Path(path)
        with sqlite3.connect(self.path) as db:
            db.execute('CREATE TABLE IF NOT EXISTS expanded_fixture_output(namespace TEXT,run TEXT,manifest BLOB,body BLOB,pin TEXT,PRIMARY KEY(namespace,run))')
    def insert(self,run,doc,cap):
        m,b,pin=package(run,doc,cap)
        with sqlite3.connect(self.path) as db:db.execute('INSERT INTO expanded_fixture_output VALUES (?,?,?,?,?)',(NAMESPACE,run,canonical(m),b,pin))
        return pin
    def readback(self,run,pin,cap):
        with sqlite3.connect(f'file:{self.path}?mode=ro',uri=True) as db:
            row=db.execute('SELECT manifest,body,pin FROM expanded_fixture_output WHERE namespace=? AND run=?',(NAMESPACE,run)).fetchone()
        if row is None or row[2]!=pin:raise ValueError('readback scope')
        m=decode(row[0],pin)
        if type(cap)!=int or not 0<cap<=MAX_OBJECT or len(row[0])+len(row[1])>cap or sha256(row[1]).hexdigest()!=m['body_sha256']:raise ValueError('bounded body integrity')
        doc=json.loads(row[1])
        expect,body,p=package(run,doc,cap)
        if expect!=m or body!=row[1] or p!=pin:raise ValueError('package integrity')
        return doc

def execute(*,scope_manifest,code_pin,spec_path,grant_raw,grant_pin,grant_public,now,run_id,receipt_pin,
            adjudication_raw,adjudication_pin,adjudication_public,cap,expiry,loader,ledger,writer,reader,signer,terminal_public):
    validate_manifest(scope_manifest,code_sha256=code_pin,fixture_sha256=SPEC_SHA)
    expected=authorization(run_id,scope_manifest,receipt_pin,adjudication_pin,cap,expiry)
    if type(now)!=int or now>=expiry:raise ValueError('expired rehearsal grant')
    verify_signed_receipt(grant_raw,grant_pin,expected,grant_public)
    # verify parsed source spec before claim; load candle fixtures only after claim.
    spec=read_spec(spec_path)
    ledger.claim(run_id,grant_pin)
    receipt,cells=loader()
    admitted=admit_adjudicated(receipt,cells,receipt_pin,adjudication_raw,adjudication_pin,adjudication_public)
    context=dict(namespace=NAMESPACE,run_id=run_id,scope_sha256=scope_manifest['sha256'],grant_sha256=grant_pin,
                 receipt_sha256=receipt_pin,adjudication_sha256=adjudication_pin,
                 input_roster_sha256=digest([dict(cell=list(k),sha256=v['sha256'],coverage=v['coverage']) for k,v in sorted(admitted.items())]))
    doc=result(spec,admitted,context)
    pin=writer.insert(run_id,doc,cap)
    if reader.readback(run_id,pin,cap)!=doc:raise ValueError('independent readback mismatch')
    terminal=dict(kind='MOCK_TERMINAL_RECEIPT',experiment=EXPERIMENT,phase='DEV',mode='SYNTHETIC_ONLY',
                  formal_execution_authorized=False,namespace=NAMESPACE,run_id=run_id,grant_sha256=grant_pin,
                  adjudication_sha256=adjudication_pin,result_sha256=doc['result_sha256'],package_sha256=pin,
                  candidate_lock=None,status='SYNTHETIC_EVIDENCE_ONLY')
    signature=signer(canonical(terminal));raw=canonical({'body':terminal,'signature':signature.hex()})
    signed_pin=sha256(raw).hexdigest()
    verify_signed_receipt(raw,signed_pin,terminal,terminal_public)
    ledger.finish(run_id,doc['result_sha256'])
    return {'package_sha256':pin,'result_sha256':doc['result_sha256'],'terminal_raw':raw,'terminal_sha256':signed_pin}

def formal_entry(*args,**kwargs):raise RuntimeError('FORMAL_ENTRY_DISABLED')
