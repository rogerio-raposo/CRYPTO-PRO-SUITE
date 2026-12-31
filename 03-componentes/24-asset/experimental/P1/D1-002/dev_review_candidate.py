"""Private local DEV review/lock-input rehearsal, never a formal lock.

Only CP92 synthetic selection evidence with a completed local claim may enter.
The local SQLite review store is not production authority or secure against its
owner/administrator. No market data, new resources, network or formal access.
"""
import json
import os
import sqlite3
import stat
from pathlib import Path
from itertools import product

from dev_selection_candidate import plain, _read_fixture
from dev_analytical_candidate import require, sha, CandidateError, formal_entry
from phase_control_d1002 import canonical, scope, EXPERIMENT, candidate_records
from synthetic_gate import SPEC_SHA
from selection_adapters import CELLS, GRID, registry
from offline_pipeline import GROUPS, compose_all, dev_references
from p1_profiles import canonical_profile_id
from scored_metrics import replay, single
from human_review import blinded_alias_map, canonical_bytes
from review_sampler import diagnostics, sample_group, answer_template
from review_package import prepare_panels, read_answers
from robust_reference import ASSETS, DEV_SEGMENTS


def _entries(obj):
    require(type(obj) is dict and set(obj) == {'entries'}, 'encoded map required')
    out = {}
    for k, v in obj['entries']:
        require(type(k) is list and len(k) == 2 and all(type(i) is str for i in k)
                and tuple(k) not in out, 'encoded map key')
        out[tuple(k)] = v
    return out


def _profiles():
    out = {}
    for tf, m in GROUPS:
        for d, p in product(registry(tf, m).values(), GRID):
            cfg = dict(zip(('q', 'b', 'm'), p))
            pid = canonical_profile_id(m, tf, d, cfg)
            require(pid not in out, 'duplicate profile registry')
            out[pid] = tf, m, d, cfg
    return out


def _selection(result, pin, identity, ledger):
    require(type(result) is dict and result.get('experiment') == EXPERIMENT
            and result.get('mode') == 'SYNTHETIC_ONLY' and result.get('phase') == 'DEV'
            and result.get('formal_execution_authorized') is False
            and result.get('manifest_sha256') == pin and result.get('identity') == identity
            and result.get('fixture_spec_sha256') == SPEC_SHA
            and result.get('candidate_lock') is None
            and result.get('review_status') == 'NOT_AUTHORIZED', 'selection scope')
    h = sha(canonical({k: v for k, v in result.items() if k != 'result_sha256'}))
    require(result.get('result_sha256') == h, 'selection digest')
    # Local receipt is an integrity anchor, not formal authorization.
    with sqlite3.connect(ledger.path) as db:
        row = db.execute('SELECT manifest,status,result FROM claims WHERE identity=?',
                         (identity,)).fetchone()
    require(row == (pin, 'COMPLETE', h), 'no matching completed selection claim')
    return _selection_contents(result,h)


def _selection_evidence(result):
    groups, ev = _entries(result['groups']), _entries(result['evidence'])
    require(set(groups) == set(ev) == set(GROUPS), 'group scope')
    selection = plain(compose_all(groups))
    require(selection == result['selection'], 'selection group identity')
    return selection,ev


def _selection_contents(result,h):
    selection,ev=_selection_evidence(result)
    ids = selection['candidates']
    require(selection['status'] == 'DIAGNOSTIC_PROPOSAL' and bool(ids),
            'review blocked without complete diagnostic proposal')
    return ids, ev, h


class ReviewStore:
    """Local private directory + transactional one-shot state, synthetic only.

    Same-user access, administrative alteration and rollback are not prevented.
    No network storage; never export the private binding as a reviewer packet.
    """
    def __init__(self, directory):
        root = Path(directory)
        root.mkdir(mode=0o700, exist_ok=True)
        st = root.lstat()
        require(stat.S_ISDIR(st.st_mode) and st.st_uid == os.getuid()
                and not st.st_mode & 0o077, 'review directory must be private')
        self.path = root / 'review.sqlite'
        try:
            fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            os.close(fd)
        except FileExistsError:
            pass
        st = self.path.lstat()
        require(stat.S_ISREG(st.st_mode) and st.st_uid == os.getuid()
                and not st.st_mode & 0o077 and st.st_nlink == 1, 'private review database required')
        with sqlite3.connect(self.path) as db:
            db.execute('''CREATE TABLE IF NOT EXISTS review
                       (identity TEXT PRIMARY KEY, manifest TEXT NOT NULL,
                       result TEXT NOT NULL, state TEXT NOT NULL,
                       binding BLOB, packet BLOB, answers BLOB)''')

    def claim(self, identity, pin, result):
        try:
            with sqlite3.connect(self.path) as db:
                db.execute('INSERT INTO review VALUES (?,?,?,\'CLAIMED\',NULL,NULL,NULL)',
                           (identity, pin, result))
        except sqlite3.IntegrityError as e:
            raise CandidateError('review claim already consumed') from e

    def finish(self, binding, packet):
        with sqlite3.connect(self.path) as db:
            require(db.execute('''UPDATE review SET state='PREPARED',binding=?,packet=?
                      WHERE identity=? AND manifest=? AND result=? AND state='CLAIMED' ''',
                (canonical(binding), canonical(packet), binding['identity'],
                 binding['manifest_sha256'], binding['result_sha256'])).rowcount == 1,
                'review completion denied')

    def _load(self, db, identity):
        row = db.execute('SELECT manifest,result,state,binding,packet FROM review WHERE identity=?',
                         (identity,)).fetchone()
        require(row is not None and row[2] in ('PREPARED', 'ANSWERED'), 'review not prepared')
        b, p = (json.loads(x) for x in row[3:])
        require(b['identity'] == identity and b['manifest_sha256'] == row[0]
                and b['result_sha256'] == row[1]
                and b['binding_sha256'] == sha(canonical({k:v for k,v in b.items() if k!='binding_sha256'}))
                and b['packet_sha256'] == sha(canonical(p)), 'stored review integrity')
        return b, p, row[2]

    def reviewer_packet(self, identity):
        with sqlite3.connect(self.path) as db:
            _, p, _ = self._load(db, identity)
            return p

    def answer_receipt(self, identity):
        """Retrieve a completed local submission, rechecking its binding."""
        with sqlite3.connect(self.path) as db:
            b, p, state = self._load(db, identity)
            require(state == 'ANSWERED', 'answers not captured')
            raw = db.execute('SELECT answers FROM review WHERE identity=?',
                             (identity,)).fetchone()[0]
            require(raw is not None, 'missing answer receipt')
            r = json.loads(raw)
            require(r.get('experiment') == EXPERIMENT and r.get('mode') == 'SYNTHETIC_ONLY'
                    and r.get('phase') == 'DEV' and r.get('identity') == identity
                    and r.get('binding_sha256') == b['binding_sha256']
                    and r.get('packet_sha256') == b['packet_sha256']
                    and r.get('status') == 'REVIEW_CAPTURED_PENDING_ADJUDICATION'
                    and r.get('candidate_lock') is None
                    and r.get('formal_execution_authorized') is False
                    and r.get('receipt_sha256') == sha(canonical({
                        k:v for k,v in r.items() if k!='receipt_sha256'})),
                    'stored answer integrity')
            require(read_answers(r['raw_csv'],p['manifests']) == r['answers'],
                    'stored CSV/parsed answers mismatch')
            return r

    def submit(self, identity, packet_sha256, csv_text):
        with sqlite3.connect(self.path) as db:
            db.execute('BEGIN IMMEDIATE')
            b, p, state = self._load(db, identity)
            require(state == 'PREPARED' and p['panels'] and
                    packet_sha256 == b['packet_sha256'], 'answer scope or already consumed')
            answers = read_answers(csv_text, p['manifests'])
            receipt = {'experiment': EXPERIMENT, 'mode':'SYNTHETIC_ONLY', 'phase':'DEV',
                       'identity':identity, 'binding_sha256':b['binding_sha256'],
                       'packet_sha256':packet_sha256, 'raw_csv':csv_text, 'answers':answers,
                       'status':'REVIEW_CAPTURED_PENDING_ADJUDICATION',
                       'candidate_lock':None, 'formal_execution_authorized':False}
            receipt['receipt_sha256'] = sha(canonical(receipt))
            require(db.execute("UPDATE review SET state='ANSWERED',answers=? WHERE identity=? AND state='PREPARED'",
                               (canonical(receipt),identity)).rowcount == 1, 'answer claim denied')
            return receipt


class _ReviewClaim:
    """Adapter for CP91 loader: independent review claim, not analytical retry."""
    def __init__(self, store, result):
        self.store, self.result = store, result

    def claim(self, identity, pin):
        self.store.claim(identity, pin, self.result)


def prepare_review(manifest, pin, identity, selection, selection_ledger, review_store, read_blob):
    ids, ev, result_pin = _selection(selection, pin, identity, selection_ledger)
    cells = _read_fixture(manifest, pin, identity, _ReviewClaim(review_store, result_pin), read_blob)
    binding,packet=_review_documents(cells,ids,ev,result_pin,identity,pin,
                                    mode='SYNTHETIC_ONLY',renderer=prepare_panels)
    review_store.finish(binding, packet)
    return binding


def _review_documents(cells,ids,ev,result_pin,identity,pin,*,mode,renderer):
    """Shared recomputation of selected profiles and private/blind documents."""
    require(set(cells)==set(scope('DEV')),'complete review input')
    reg = _profiles()
    runs, records, aliases = {}, [], {}
    # Validate all selected replay identities, metrics and references before sampling.
    for pid in ids:
        tf, method, detector, params = reg[pid]
        e = ev[tf, method]['profiles'][pid]
        require(e['status'] == 'ADMISSIBLE' and e['fixture']['gate'] == 'PASS',
                'candidate evidence not admissible')
        scored = _entries(e['cells'])
        require(set(scored) == set(CELLS), 'selected cell scope')
        metrics = {}
        for a, s in CELLS:
            k = a, tf, s
            source = cells[k]
            w = scope('DEV')[k]
            r = replay(source['rows'], w, profile_id=pid, detector=detector, structural=params)
            m = single(source['rows'], r, w)
            require(not m['hard_blocker'] and
                    m['counts']['scored_bars'] == source['coverage']['score_kept'] and
                    r['analysis_island_count'] == source['islands'] and
                    plain(m | {'run_sha256':r['run_sha256']}) == scored[a,s],
                    'selected replay evidence mismatch')
            metrics[a,s] = m['metrics']
            runs[pid,k] = r
        require(plain(dev_references(metrics)) == e['references'], 'reference evidence mismatch')
        records.append({'profile_id':pid, 'reference_sha256':sha(canonical(e['references'])),
                        'evidence_sha256':sha(canonical(e))})
    records = candidate_records(records)
    manifests, panels, omitted = [], [], []
    for tf in ('4h','1d'):
        selected = [p for p in ids if reg[p][0] == tf]
        if not selected:
            omitted += [[a,tf] for a in ASSETS]
            continue
        alias = blinded_alias_map(selected)
        aliases[tf] = alias
        for a in ASSETS:
            windows = []
            for s in DEV_SEGMENTS:
                k = a, tf, s
                windows.extend(diagnostics(cells[k]['rows'], scope('DEV')[k],
                                           {p:runs[p,k] for p in selected}, s, alias))
            m = sample_group(phase='DEV', asset=a, timeframe=tf, windows=windows, alias_map=alias)
            manifests.append(m)
            for j, c in enumerate(m['cases'],1):
                if c['status'] != 'SELECTED':
                    continue
                k = a, tf, c['window']['segment']
                panel = renderer(m,j,cells[k]['rows'],scope('DEV')[k],
                                       {p:runs[p,k] for p in selected},alias)
                require(panel['candles'][-1]['interval_end_us'] == panel['focal_us'],
                        'panel beyond focal')
                panels.append(panel)
    require(len(panels) <= 8, 'DEV review capacity')
    # Legacy manifest hashes use Decimal-as-string canonicalization. Round-trip
    # that same representation, not the selection adapter's tagged Decimal form.
    packet = json.loads(canonical_bytes({'experiment':EXPERIMENT,'mode':mode,
             'phase':'DEV','manifests':manifests,'panels':panels,
             'no_selected_profiles':omitted,'answer_template':answer_template(manifests)}))
    # Private identity map is excluded from the reviewer packet.
    binding = {'experiment':EXPERIMENT,'mode':mode,'phase':'DEV',
               'identity':identity,'manifest_sha256':pin,'result_sha256':result_pin,
               'records':records,'reference_sha256':sha(canonical([{
                   'profile_id':r['profile_id'],'reference_sha256':r['reference_sha256']} for r in records])),
               'alias_maps':aliases,'packet_sha256':sha(canonical(packet)),
               'status':'PENDING_HUMAN_REVIEW' if panels else 'HOLD_NO_ELIGIBLE_CASE',
               'candidate_lock':None,'formal_execution_authorized':False}
    binding['binding_sha256'] = sha(canonical(binding))
    return binding,packet
