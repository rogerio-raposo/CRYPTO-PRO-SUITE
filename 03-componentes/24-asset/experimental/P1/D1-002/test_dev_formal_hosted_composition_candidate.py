"""Offline test of the staged composition. All inputs and credentials are artificial."""
import unittest
from unittest.mock import patch
from dev_formal_hosted_composition_candidate import *
from dev_formal_hosted_composition_candidate import _cells
from dev_formal_flow_candidate import _ClaimProof, _input_context
from dev_selection_candidate import _read_fixture, _result, SPEC
from dev_review_candidate import _selection_contents, _review_documents
from review_package import prepare_panels
from synthetic_gate import read_spec
from dev_formal_ports_candidate import FormalOutputCandidate, ControlPortCandidate, activation_candidate
from dev_formal_terminal_candidate import ReceiptAnchorCandidate
from test_dev_formal_terminal_candidate import GitMock
import test_dev_formal_flow_candidate as flow_fixture
import test_dev_formal_ports_candidate as ports
import test_dev_review_candidate as fixtures
import json

class CompositionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixtures.TestReviewCandidate.setUpClass()
        f = fixtures.TestReviewCandidate
        cls.cells = _read_fixture(f.raw, f.pin, f.m['identity'],
                                  _ClaimProof(f.m['identity'], f.pin),f.blobs.__getitem__)
        # All actual detector groups measured on the full 32-cell artificial roster.
        cls.full = _result(read_spec(SPEC),cls.cells,f.m['identity'],f.pin,mode='SYNTHETIC_ONLY')
        # Positive selection deliberately simulated, replay/metrics/review of the
        # selected profile actually measured. Not a scientific selection pass.
        helper=flow_fixture.FlowTest();helper.pid=f.pid
        with patch('dev_selection_candidate._groups', side_effect=helper.positive_groups):
            cls.positive = _result(read_spec(SPEC),cls.cells,f.m['identity'],f.pin,mode='SYNTHETIC_ONLY')

    def setUp(self):
        self.t=ports.FormalPortsTests();self.t.setUp()
        t=self.t; cap=32*1024*1024
        self.a=activation_candidate(t.s,t.plan|{'max_total_bytes':cap},t.c,t.o|{'max_total_bytes':cap})
        self.claimed=False;self.done=False;self.reads=0
        self.s=t.s;self.state=t.e|{'claim_head':self.a['claim_head'],'status':'CLAIMED','package_sha256':None}
        self.rows={};self.roles=[]
        self.result=self.shaped(self.positive)
        self.port=FormalOutputCandidate(self.a,self.transport)

    def shaped(self,source):
        r=dict(source,mode=self.s['mode'],identity=self.s['authorization_id'],manifest_sha256=self.s['dataset_manifest'],
               admission=_input_context(self.s,self.t.e,self.a['claim_head'],self.cells))
        r['result_sha256']=sha(canonical({k:v for k,v in r.items() if k!='result_sha256'}))
        return r

    def transport(self,role,q,args):
        self.roles.append(role)
        if role=='analytic_claim':
            require(not self.claimed,'duplicate claim');self.claimed=True
            return self.a['claim_head']
        if role=='analytic_finalize':
            require(self.claimed and not self.done,'completion');self.done=True
            return args[-1]
        if role=='output_publish':
            _,_,stage,_,_,m,b,c=args
        elif role=='output_answer':
            _,_,_,_,m,b=args;stage='ANSWERS';c=None
        elif role=='output_verify':return self.rows[args[2]]
        elif role=='output_delivery':
            _,_,pin=args
            p,m,b,c=self.rows['REVIEW'];require(p==pin,'wrong packet')
            return sha(c),c
        else:raise AssertionError(role)
        require(stage not in self.rows,'duplicate package')
        self.rows[stage]=(sha(m),m,b,c)
        return sha(m)

    def control(self):
        if not self.claimed:return None
        return self.state if not self.done else self.state|{'status':'COMPLETE','package_sha256':self.rows['RESULT'][0]}

    def source(self,*args):
        require(self.claimed,'source before claim')
        self.reads+=1
        return self.cells

    def review_docs(self,s,cells,result,r,state,decision):
        ids,ev,h=_selection_contents(result,result['result_sha256'])
        return _review_documents(cells,ids,ev,h,s['authorization_id'],s['dataset_manifest'],
                                 mode=s['mode'],renderer=prepare_panels)

    def stages(self):
        claim_stage(self.a,ControlPortCandidate(self.a,self.transport))
        state=claim_read_stage(self.a,self.control)
        opts=dict(decision=b'artificial',receipt=b'artificial',provenance=b'artificial',aws_factory=lambda:None,writer=self.port)
        with patch('dev_formal_hosted_composition_candidate._cells',side_effect=self.source),              patch('dev_formal_hosted_composition_candidate._selection_recipe',return_value=self.result):
            d=result_stage(self.a,state,**opts)
        proof=verify_result_stage(self.a,d,reader=self.port,control_reader=self.control)
        t=sign_stage(self.a,d,proof,self.t.sk.sign)
        complete_stage(self.a,t,ControlPortCandidate(self.a,self.transport))
        g=GitMock(t['raw'],t['pin']);anchor=ReceiptAnchorCandidate(g,self.a['signer_public'])
        state=terminal_read_stage(self.a,t,self.control)
        pub=publish_stage(self.a,t,control_reader=lambda:state,anchor=anchor,expected_head=g.old)
        return d,t,pub,anchor,opts

    def test_claim_gate_and_live_entry(self):
        with self.assertRaises(CandidateError):live_entry()
        with patch('dev_formal_hosted_composition_candidate._cells',side_effect=AssertionError('preclaim read')):
            with self.assertRaises(CandidateError):result_stage(self.a,None,decision=b'',receipt=b'',provenance=b'',aws_factory=lambda:None,writer=self.port)
        self.assertEqual(self.roles,[])

    def test_full_staged_review_and_separate_answers(self):
        d,t,pub,anchor,opts=self.stages()
        # Neither result nor source bytes are transported as stage metadata.
        self.assertEqual(set(d),{'evidence','claim_head','result_sha256','package_sha256','input_sha256'})
        with patch('dev_formal_hosted_composition_candidate._cells',side_effect=self.source),              patch('dev_formal_hosted_composition_candidate._selection_recipe',return_value=self.result),              patch('dev_formal_hosted_composition_candidate._review_recipe',side_effect=self.review_docs):
            review=review_stage(self.a,t,self.control(),pub,anchor=anchor,**opts)
        self.assertEqual(self.reads,2)
        v=review_verify_stage(self.a,t,self.control(),pub,review,anchor=anchor,reader=self.port)
        packet=delivery_stage(self.a,t,self.control(),pub,v,anchor=anchor,delivery=self.port)
        self.assertTrue(packet['panels']);self.assertNotIn('records',packet)
        self.assertNotIn('ANSWERS',self.rows)
        pdf,template=render_private_packet(packet,v)
        self.assertTrue(pdf.startswith(b'%PDF'));self.assertEqual(template,packet['answer_template'])
        lines=template.splitlines();csv=lines[0]+'\n'+'\n'.join(x.split(';')[0]+';YES;NO;NO;YES;INDETERMINATE;YES;NO;' for x in lines[1:])+'\n'
        sub={'reviewer':'rogerio-raposo','scope_sha':scope_digest(self.s),'review_package_sha':v['package_sha256'],
             'packet_sha':v['packet_sha256'],'csv':csv}
        for override in ({'reviewer':'other'},{'csv':template},{'packet_sha':'9'*64}):
            with self.assertRaises((CandidateError,ValueError)):
                answers_stage(self.a,t,self.control(),pub,v,packet,anchor=anchor,
                              authenticated_submission=lambda:sub|override,writer=self.port)
        self.assertNotIn('ANSWERS',self.rows)
        ans=answers_stage(self.a,t,self.control(),pub,v,packet,anchor=anchor,authenticated_submission=lambda:sub,writer=self.port)
        answers_verify_stage(self.a,t,self.control(),pub,v,packet,ans,anchor=anchor,reader=self.port)
        with self.assertRaises(CandidateError):
            answers_stage(self.a,t,self.control(),pub,v,packet,anchor=anchor,authenticated_submission=lambda:sub,writer=self.port)
        sizes={stage:sum(len(b) for b in row[1:] if b is not None) for stage,row in self.rows.items()}
        print('SYNTHETIC_POSITIVE_PACKAGE_BYTES',json.dumps(sizes,sort_keys=True),'PDF_BYTES',len(pdf))
        self.assertEqual(ans['status'],'REVIEW_CAPTURED_PENDING_ADJUDICATION')

    def test_drift_or_unpublished_receipt_denied(self):
        d,t,pub,anchor,opts=self.stages()
        with patch('dev_formal_hosted_composition_candidate._cells',side_effect=AssertionError('bad receipt read')):
            with self.assertRaises(CandidateError):
                review_stage(self.a,t,self.control(),pub|{'receipt_pin':'9'*64},anchor=anchor,**opts)
        with patch('dev_formal_hosted_composition_candidate._cells',side_effect=self.source),              patch('dev_formal_hosted_composition_candidate._selection_recipe',return_value=self.shaped(self.full)):
            with self.assertRaises(CandidateError):
                review_stage(self.a,t,self.control(),pub,anchor=anchor,**opts)
        self.assertNotIn('REVIEW',self.rows)

    def test_full_detector_roster_noneligible_and_size(self):
        self.result=self.shaped(self.full)
        d,t,pub,anchor,opts=self.stages()
        with patch('dev_formal_hosted_composition_candidate._cells',side_effect=self.source),              patch('dev_formal_hosted_composition_candidate._selection_recipe',return_value=self.result):
            out=review_stage(self.a,t,self.control(),pub,anchor=anchor,**opts)
        self.assertEqual(out['status'],'NO_REVIEW_ELIGIBLE')
        self.assertNotIn('REVIEW',self.rows)
        print('SYNTHETIC_FULL_DETECTOR_RESULT_BYTES',sum(len(b) for b in self.rows['RESULT'][1:] if b is not None))


class JobBindingTests(unittest.TestCase):
    def setUp(self):
        self.t=ports.FormalPortsTests();self.t.setUp()
        self.a=self.t.a;self.s=self.t.s;self.state=self.t.state

    def test_authenticated_job_predecessors_before_role_binding(self):
        stage='result_write'; requested=[]
        names=['admit','claim','claim_read',stage]
        jobs=[{'name':n,'id':i+1,'run_id':self.t.e['run_id'],'run_attempt':1,
               'head_sha':self.s['runner_sha'],
               'status':'in_progress' if n==stage else 'completed',
               'conclusion':None if n==stage else 'success'} for i,n in enumerate(names)]
        api={'total_count':len(jobs),'jobs':jobs}
        needs={'admit':{'scope_sha':scope_digest(self.s),'approval_sha':self.t.e['approval_sha']},'claim_read':self.state}
        for bad in (api|{'jobs':[j|{'head_sha':'0'*40} for j in jobs]},
                    api|{'jobs':[j|{'conclusion':'failure'} if j['name']=='claim_read' else j for j in jobs]}):
            with self.assertRaises(CandidateError):bind_stage(self.a,stage,needs,bad,requested.append)
        self.assertEqual(requested,[])
        bound=bind_stage(self.a,stage,needs,api,requested.append)
        self.assertEqual(set(bound),{'prepared_s3_ro','output_publish'})
        self.assertEqual(requested,['prepared_s3_ro','output_publish'])
        self.assertNotIn('answer_write',JOBS)


    def test_dispatch_claim_and_independent_read(self):
        e=self.t.e
        def api(stage):
            names=['admit','claim'] if stage=='claim' else ['admit','claim','claim_read']
            return {'total_count':len(names),'jobs':[{
                'name':n,'id':i+1,'run_id':e['run_id'],'run_attempt':1,'head_sha':self.s['runner_sha'],
                'status':'in_progress' if n==stage else 'completed',
                'conclusion':None if n==stage else 'success'} for i,n in enumerate(names)]}
        pin=self.a['claim_head']
        ad={'scope_sha':scope_digest(self.s),'approval_sha':e['approval_sha']}
        roles=[]
        def provider(role):
            roles.append(role)
            if role=='analytic_claim':
                return lambda r,q,args:pin
            if role=='analytic_verify':
                return lambda r,q,args:tuple(self.state[k] for k in ('scope_sha','approval_sha','authorization_id','run_id','attempt','claim_head','status','package_sha256'))
            raise AssertionError(role)
        payload=dispatch_stage(self.a,'claim',{'admit':ad},api('claim'),provider)
        self.assertEqual(payload,{'claim_head':pin})
        self.assertEqual(dispatch_stage(self.a,'claim_read',{'admit':ad,'claim':payload},
                                       api('claim_read'),provider),self.state)
        self.assertEqual(roles,['analytic_claim','analytic_verify'])
        with self.assertRaises(CandidateError):
            dispatch_stage(self.a,'result_write',{'admit':ad,'claim_read':None},api('claim_read'),provider)
        self.assertEqual(roles,['analytic_claim','analytic_verify'])

    def test_terminal_read_rejects_mismatched_state(self):
        t=self.t; a=self.a
        p=FormalOutputCandidate(a,t.transport)
        pin=p.publish('RESULT',t.h,t.docs,t.state)
        v=p.verify('RESULT',t.h,pin,t.state)
        d={'evidence':t.e,'claim_head':a['claim_head'],'result_sha256':t.h,
           'package_sha256':pin,'input_sha256':'7'*64}
        b=receipt_body(t.s,d,v);raw=canonical({'body':b,'signature':t.sk.sign(canonical(b)).hex()})
        terminal={'dispatch':d,'verified':v,'raw':raw,'pin':sha(raw)}
        done=t.state|{'status':'COMPLETE','package_sha256':pin}
        self.assertEqual(terminal_read_stage(a,terminal,lambda:done),done)
        with self.assertRaises(CandidateError):terminal_read_stage(a,terminal,lambda:t.state)
        with self.assertRaises(CandidateError):terminal_read_stage(a,terminal|{'pin':'9'*64},lambda:done)
