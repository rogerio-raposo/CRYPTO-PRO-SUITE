import tempfile
import sqlite3
import unittest
from pathlib import Path
from unittest.mock import patch

from dev_review_candidate import (
    ReviewStore, prepare_review, canonical, sha, _profiles, _selection, CandidateError,
    GROUPS, compose_all, scope, CELLS, replay, single, dev_references, EXPERIMENT,
    formal_entry,
)
from dev_selection_candidate import execute_fixture_selection
from dev_analytical_candidate import FixtureLedger, rows_from_blob
from test_dev_analytical_candidate import fixture, artifact


class TestReviewCandidate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m, cls.blobs = fixture()
        cls.m['identity'] = 'FIXTURE-CP93'
        # A deterministic artificial 1d zigzag; preserve exact gaps/calendar.
        for c in cls.m['cells']:
            if c['timeframe'] != '1d':
                continue
            for kind in ('audit','analytical'):
                ref = c[kind]
                rows = rows_from_blob(cls.blobs[ref['path']], ref)
                for r in rows:
                    j = (r['open_time_us'] - c['prefix_start_us']) // 86_400_000_000
                    v = 100 + 5 * (j % 12 if j % 12 <= 6 else 12 - j % 12)
                    r.update(open=str(v),close=str(v),high=str(v+1),low=str(v-1))
                c[kind], cls.blobs[ref['path']] = artifact(rows, ref['path'])
        cls.raw = canonical(cls.m)
        cls.pin = sha(cls.raw)
        cls.pid = next(p for p,(tf,m,d,c) in _profiles().items()
                       if tf == '1d' and m == 'M2')

    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        self.ledger = FixtureLedger(self.root/'claims.sqlite')
        self.store = ReviewStore(self.root/'review')
        self.reads = []

    def read(self, p):
        self.reads.append(p)
        return self.blobs[p]

    def selection(self, hold=False, corrupt_metrics=False):
        # Proposal decision simulated. Selected profile replay/metrics/references
        # are computed from the actual synthetic inputs, no mocked run data.
        def groups(spec, cells):
            group = {(tf,m):{'scope':'OFFLINE_REHEARSAL','timeframe':tf,'method':m,
                              'status':'NO_ADMISSIBLE_PROFILE','candidates':()}
                     for tf,m in GROUPS}
            e = {g:{} for g in GROUPS}
            if hold:
                group['1d','M2']['status'] = 'INCONCLUSIVE'
            else:
                tf,m,d,cfg = _profiles()[self.pid]
                scores = {}
                for a,s in CELLS:
                    k = a,tf,s; rows = cells[k]['rows']; w = scope('DEV')[k]
                    r = replay(rows,w,profile_id=self.pid,detector=d,structural=cfg)
                    scores[a,s] = single(rows,r,w) | {'run_sha256':r['run_sha256']}
                refs = dev_references({k:v['metrics'] for k,v in scores.items()})
                if corrupt_metrics:
                    scores[CELLS[0]]['run_sha256'] = '0'*64
                e[tf,m] = {'profiles':{self.pid:{'status':'ADMISSIBLE','fixture':{'gate':'PASS'},
                                      'cells':scores,'references':refs}}}
                group[tf,m].update(status='DIAGNOSTIC_PROPOSAL',candidates=(self.pid,))
            return compose_all(group),group,e
        with patch('dev_selection_candidate._groups',side_effect=groups):
            return execute_fixture_selection(self.raw,self.pin,self.m['identity'],self.ledger,self.read)

    def prepare(self, r, reader=None):
        return prepare_review(self.raw,self.pin,self.m['identity'],r,self.ledger,self.store,reader or self.read)

    def test_measured_review_roundtrip_and_reopen(self):
        r = self.selection()
        b = self.prepare(r)
        self.assertEqual(len(self.reads),128)
        self.assertEqual(b['status'],'PENDING_HUMAN_REVIEW')
        self.assertEqual(len(b['records']),1)
        self.assertIsNone(b['candidate_lock'])
        p = ReviewStore(self.root/'review').reviewer_packet(self.m['identity'])
        self.assertEqual(len(p['manifests']),4)
        self.assertEqual(len(p['panels']),4)
        self.assertEqual(len(p['no_selected_profiles']),4)
        self.assertNotIn(self.pid,canonical(p).decode())
        for pane in p['panels']:
            self.assertEqual(pane['candles'][-1]['interval_end_us'],pane['focal_us'])
            self.assertLessEqual(len(pane['panels']),2)
        with self.assertRaises(CandidateError):
            self.prepare(r)
        with self.assertRaises(CandidateError):
            self.store.submit(self.m['identity'],'0'*64,p['answer_template'])
        with self.assertRaises(ValueError):
            self.store.submit(self.m['identity'],b['packet_sha256'],p['answer_template'])
        lines = p['answer_template'].splitlines()
        ans = lines[0]+'\n'+'\n'.join(x.split(';')[0]+';YES;NO;NO;YES;INDETERMINATE;YES;NO;"notes; kept"' for x in lines[1:])+'\n'
        receipt = self.store.submit(self.m['identity'],b['packet_sha256'],ans)
        self.assertEqual(receipt['status'],'REVIEW_CAPTURED_PENDING_ADJUDICATION')
        self.assertEqual(len(receipt['answers']['answers']),4)
        self.assertEqual(receipt['answers']['answers'][0]['Nota'],'notes; kept')
        self.assertEqual(receipt['raw_csv'],ans)
        self.assertIsNone(receipt['candidate_lock'])
        self.assertFalse(receipt['formal_execution_authorized'])
        self.assertEqual(ReviewStore(self.root/'review').answer_receipt(self.m['identity']),receipt)
        with self.assertRaises(CandidateError):
            self.store.submit(self.m['identity'],b['packet_sha256'],ans)
        tampered = receipt | {'status':'APPROVED'}
        with sqlite3.connect(self.store.path) as db:
            db.execute('UPDATE review SET answers=? WHERE identity=?',
                       (canonical(tampered),self.m['identity']))
        with self.assertRaises(CandidateError):
            self.store.answer_receipt(self.m['identity'])

    def test_inconclusive_does_not_read(self):
        r = self.selection(hold=True)
        self.assertEqual(len(self.reads),64)
        with self.assertRaises(CandidateError):
            self.prepare(r)
        self.assertEqual(len(self.reads),64)

    def test_rehashed_result_not_anchored(self):
        r = self.selection()
        r['evidence']['entries'][0][1]['untrusted'] = 'modified'
        r['result_sha256'] = sha(canonical({k:v for k,v in r.items() if k!='result_sha256'}))
        with self.assertRaises(CandidateError):
            self.prepare(r)
        self.assertEqual(len(self.reads),64)

    def test_replay_mismatch_rejected(self):
        r = self.selection(corrupt_metrics=True)
        with self.assertRaises(CandidateError):
            self.prepare(r)
        self.assertEqual(len(self.reads),128)
        with self.assertRaises(CandidateError):
            self.prepare(r)

    def test_all_blobs_before_replay(self):
        r = self.selection()
        last = sorted(self.m['cells'],key=lambda c:(c['asset'],c['timeframe'],c['segment']))[-1]['analytical']['path']
        def corrupt(path):
            return self.read(path)+(b'X' if path==last else b'')
        with patch('dev_review_candidate.replay',side_effect=AssertionError('early replay')):
            with self.assertRaises(CandidateError):
                self.prepare(r, corrupt)
        self.assertEqual(len(self.reads),128)
        with self.assertRaises(CandidateError):
            self.prepare(r)

    def test_no_eligible_case_holds_and_denies_answer(self):
        r = self.selection()
        with patch('dev_review_candidate.diagnostics',return_value=()):
            b = self.prepare(r)
        self.assertEqual(b['status'],'HOLD_NO_ELIGIBLE_CASE')
        packet = self.store.reviewer_packet(self.m['identity'])
        self.assertEqual(packet['panels'],[])
        self.assertTrue(all(m['cases'][0]['status']=='NO_ELIGIBLE_CASE'
                            for m in packet['manifests']))
        with self.assertRaises(CandidateError):
            self.store.submit(self.m['identity'],b['packet_sha256'],packet['answer_template'])

    def test_private_permissions_and_formal_denial(self):
        (self.root/'review').chmod(0o755)
        with self.assertRaises(CandidateError):
            ReviewStore(self.root/'review')
        with self.assertRaises(CandidateError):
            formal_entry(self.read)
        self.assertEqual(self.reads,[])

if __name__=='__main__':
    unittest.main()
