"""Read-only DEV byte preflight candidate. No connected CLI or workflow enabled.

Every real call requires an independently pinned owner record, immutable source
identity and authenticated GitHub run metadata. The injected port must be bound
to the existing preparation verifier's storage:read credential only, under a
separate authorization. No database, acquisition, detector, writer or secret
reader is called by this module. Never log candle bodies.
"""
import json
import tempfile
from pathlib import Path
from dev_analytical_candidate import (
    require, sha, decode, check_cells, rows_from_blob, _validate_cell,
    verify_real_metadata, validate_fixture_cell, CandidateError,
    ANCHOR, MANIFEST, DECISION, RECEIPT, PROVENANCE, RUN, MAX_GZIP,
)
from dev_runtime_candidate import (
    approval, check_scope, real_input_inventory, scope_digest, ScopedS3,
    BUCKET, PREPARED, pin_nonzero,
)
from phase_control_d1002 import canonical, EXPERIMENT

WORKFLOW='.github/workflows/asset-dev-analytical-bytes-preflight.yml'
REPO='rogerio-raposo/CRYPTO-PRO-SUITE'
ACTOR='rogerio-raposo'
MANIFEST_KEY=PREPARED+'prepared-manifest.json'
MANIFEST_CAP=2*1024*1024
REAL_TOTAL=3082322
EXPECTED_KEYS=64
# Deliberately inactive: no workflow activation or credential retrieval.
LIVE_ENABLED=False


def run_identity(api_run, scope):
    """API response, not dispatch input; transport must authenticate GitHub."""
    s=check_scope(scope)
    require(type(api_run) is dict and
            api_run.get('event')=='workflow_dispatch' and
            api_run.get('run_attempt')==1 and type(api_run['run_attempt']) is int and
            type(api_run.get('id')) is int and api_run['id']>0 and
            api_run.get('head_sha')==s['runner_sha'] and
            api_run.get('path')==WORKFLOW and
            api_run.get('status')=='in_progress' and
            api_run.get('repository',{}).get('full_name')==REPO and
            api_run.get('head_repository',{}).get('full_name')==REPO and
            api_run.get('actor',{}).get('login')==ACTOR and
            api_run.get('triggering_actor',{}).get('login')==ACTOR,
            'preflight run identity')
    return {'id':api_run['id'],'attempt':1,'head_sha':s['runner_sha'],
            'event':'workflow_dispatch','repository':REPO,'actor':ACTOR}


def authorize_preflight(scope, raw, pin, now, api_run, *, actual_identity):
    """Independent expected pin AND actual measured checkout identity required.

    actual_identity is produced from the checked-out bundle, not dispatch data.
    No storage access happens in this function.
    """
    s=check_scope(scope)
    require(s['mode']=='REAL_DEV_ANALYTICAL_CANDIDATE' and
            s['purpose']=='READONLY_BYTES_PREFLIGHT' and
            s['freeze_sha'] is None,'preflight-only scope')
    fields={'runner_sha','code_sha','config_sha','dependencies_sha'}
    require(type(actual_identity) is dict and set(actual_identity)==fields and
            all(s[k]==actual_identity[k] for k in fields),'checkout identity')
    return approval(raw,pin,s,now,run_identity(api_run,s))


def read_manifest(aws):
    """Bounded single GET of the exact manifest; length learned from range.

    The existing CP64 bridge caps child file writes at requested maximum.
    A shorter complete response is allowed only for this fixed metadata key.
    No HEAD, LIST, fallback, retries or market access.
    """
    with tempfile.TemporaryDirectory() as d:
        f=Path(d)/'manifest'
        resp=json.loads(aws('RO',['s3api','get-object','--bucket',BUCKET,
              '--key',MANIFEST_KEY,'--range',f'bytes=0-{MANIFEST_CAP-1}',
              str(f),'--output','json']))
        n=resp.get('ContentLength')
        require(type(n) is int and 0<n<=MANIFEST_CAP and
                resp.get('ContentRange')==f'bytes 0-{n-1}/{n}' and
                f.is_file() and not f.is_symlink() and f.stat().st_size==n,
                'manifest complete bounded range')
        b=f.read_bytes()
    decode(b,MANIFEST)
    return b


def _read_cells(by, gm, read, validate):
    """All 32 cells or fail closed; only non-price evidence returned."""
    out=[]
    for k,c in sorted(by.items()):
        a,b=(rows_from_blob(read(c[n]),c[n]) for n in ('audit','analytical'))
        islands=validate(c,gm[k[0],k[2]],a,b)
        out.append({'cell':list(k),'islands':len(islands),
                    'scored_bars':c['coverage']['score_kept'],
                    'audit_sha256':c['audit']['stored_sha256'],
                    'analytical_sha256':c['analytical']['stored_sha256']})
    require(len(out)==32,'complete preflight')
    return out


def verified_readonly_candidate(scope, raw, pin, now, api_run, *, actual_identity,
                               decision, receipt, provenance, aws):
    """Future connected call contract; no default clients or live entry.

    Not a formal execution: no detector, claim, result publication, or locks.
    To be invoked only after separate owner authorization and hosted identity
    verification, from an explicitly enabled read-only workflow.
    """
    ev=authorize_preflight(scope,raw,pin,now,api_run,actual_identity=actual_identity)
    # Reject invalid pinned metadata before credential use. Signed metadata
    # reconciliation follows the one permitted manifest GET.
    decode(receipt,RECEIPT);decode(provenance,PROVENANCE)
    by,gm,allowed=real_input_inventory(decision)
    require(len(allowed)==EXPECTED_KEYS and sum(allowed.values())==REAL_TOTAL and
            all(n<=MAX_GZIP for n in allowed.values()),'CP90 exact inventory')
    manifest=read_manifest(aws)
    md=verify_real_metadata(decision,manifest,receipt,provenance,anchor=ANCHOR)
    ro=ScopedS3(aws,'RO',allowed)
    rows=_read_cells(by,gm,lambda ref:ro.get(PREPARED+ref['path'],
                    ref['stored_bytes'],ref['stored_sha256']),
                    lambda c,g,a,b:_validate_cell(c,g,a,b,instrument=c['asset'],venue='Binance Spot'))
    evidence={'kind':'DEV_BYTES_PREFLIGHT','status':'BYTES_VERIFIED_NO_ANALYSIS',
              'experiment':EXPERIMENT,'phase':'DEV','run_id':RUN,
              'github_run_id':ev['run_id'],'approval_sha256':ev['approval_sha'],
              'scope_sha256':scope_digest(scope),'anchor':ANCHOR,
              'manifest_sha256':MANIFEST,'adjudication_sha256':DECISION,
              'gap_occurrences':md['gap_occurrences'],'objects':EXPECTED_KEYS,
              'stored_bytes':REAL_TOTAL,'manifest_bytes':len(manifest),'cells':rows,
              'formal_execution_authorized':False,'execution_frozen':False}
    return evidence|{'evidence_sha256':sha(canonical(evidence))}


def synthetic_preflight(manifest,pin,aws):
    """Actual complete artificial byte validation without replay or market I/O."""
    m=decode(manifest,pin)
    require(m.get('mode')=='SYNTHETIC_ONLY' and m.get('phase')=='DEV' and
            m.get('experiment')==EXPERIMENT and m.get('formal_execution_authorized') is False and
            type(m.get('identity')) is str and m['identity'].startswith('FIXTURE-'),
            'fixture only')
    by,gm=check_cells(m['cells'],m['gap_lists'])
    require(all(c['dataset_version']==f'FIXTURE-{c["asset"]}-{c["segment"]}'
                for c in by.values()),'fixture identity')
    prefix='d1-002-analytics/synthetic-only/preflight/'
    allowed={prefix+c[n]['path']:c[n]['stored_bytes'] for c in by.values()
             for n in ('audit','analytical')}
    require(len(allowed)==64,'synthetic inventory')
    ro=ScopedS3(aws,'RO',allowed)
    rows=_read_cells(by,gm,lambda ref:ro.get(prefix+ref['path'],ref['stored_bytes'],
                    ref['stored_sha256']),validate_fixture_cell)
    evidence={'kind':'SYNTHETIC_BYTES_PREFLIGHT','status':'SYNTHETIC_BYTES_VERIFIED_ONLY',
              'experiment':EXPERIMENT,'phase':'DEV','objects':len(allowed),
              'stored_bytes':sum(allowed.values()),'cells':rows,
              'formal_execution_authorized':False}
    return evidence|{'evidence_sha256':sha(canonical(evidence))}


def live_entry(*args,**kwargs):
    raise CandidateError('CONNECTED_PREFLIGHT_DISABLED_PENDING_OWNER_AUTHORIZATION')
