"""Offline formal transport contract. No DSN, driver import, client factory,
live runner, or permission to connect. Injected DB-API rehearsals only.
A later hosted binding must establish trusted inputs independently; these
Python checks are not an authentication or credential boundary.
"""
from dataclasses import dataclass
import re
from dev_runtime_candidate import check_scope, scope_digest, pin_nonzero, require, sha, canonical, MAX_OBJECT
from dev_formal_flow_candidate import ControlStateReader, _claim_binding, _control_complete, receipt_body, verify_signed_receipt
from dev_relational_output_candidate import Package, _make_package, _verify_readback, _previous, _packet_shape
import json

CLAIM='SELECT cps_asset_analytics.claim(%s,%s,%s,%s,%s)'
COMPLETE='SELECT cps_asset_analytics.complete(%s,%s,%s,%s,%s,%s,%s)'
PUBLISH='SELECT cps_asset_output.publish_result_review(%s,%s,%s,%s,%s,%s,%s,%s)'
ANSWER='SELECT cps_asset_output.publish_answers(%s,%s,%s,%s,%s,%s)'
VERIFY='SELECT * FROM cps_asset_output.read_package(%s,%s,%s)'
DELIVER='SELECT * FROM cps_asset_output.read_packet(%s,%s,%s)'
IDENTITY="SELECT session_user::text,current_user::text,current_database()"
ROLE_SQL={
    'analytic_claim':(CLAIM,5,True,1),
    'analytic_finalize':(COMPLETE,7,True,1),
    'analytic_verify':(ControlStateReader.QUERY,1,False,8),
    'output_publish':(PUBLISH,8,True,1),
    'output_answer':(ANSWER,6,True,1),
    'output_verify':(VERIFY,3,False,4),
    'output_delivery':(DELIVER,3,False,2),
}

@dataclass(frozen=True)
class Binding:
    role:str
    login:str
    database:str

class FixedRoleSql:
    """One role/connection, exactly one statement per call; no dynamic SQL.
    Always require client-side TLS on the same connection and exact SQL
    session identity, and close the connection.
    TLS hostname/certificate verification belongs to the future driver factory.
    """
    def __init__(self,binding,factory,*,observe=None):
        require(type(binding) is Binding and binding.role in ROLE_SQL and
                all(type(x) is str and re.fullmatch(r'[a-z_][a-z0-9_]{0,62}',x)
                    for x in (binding.login,binding.database)),'role binding')
        self.binding,self.factory=binding,factory
        self.mark=observe or (lambda _:None)

    def __call__(self,role,sql,args):
        self.mark('SQL_FIXED_QUERY')
        expected,n,write,width=ROLE_SQL[self.binding.role]
        require(role==self.binding.role and sql==expected and type(args) is tuple and len(args)==n,'fixed role query')
        self.mark('SQL_CONNECT')
        db=self.factory()
        try:
            self.mark('SQL_TRANSACTION')
            require(db.autocommit is False,'explicit transaction required')
            # Neon terminates TLS at its proxy, so pg_stat_ssl on compute
            # cannot attest the client hop. The locked psycopg PGconn exposes
            # libpq PQsslInUse on this very connection; no fallback.
            self.mark('SQL_TLS_EVIDENCE')
            try:tls=db.pgconn.ssl_in_use
            except Exception:
                require(False,'client TLS evidence unavailable')
            require(tls is True,'client TLS evidence required')
            with db.cursor() as c:
                if not write:c.execute('SET TRANSACTION READ ONLY')
                self.mark('SQL_IDENTITY_QUERY')
                c.execute(IDENTITY)
                self.mark('SQL_SESSION_IDENTITY')
                identity=c.fetchone()
                require(type(identity) is tuple and identity==(self.binding.login,self.binding.login,self.binding.database)
                        and c.fetchone() is None,'session role/database')
                self.mark('SQL_EXECUTE')
                c.execute(sql,args)
                self.mark('SQL_RESULT_SHAPE')
                row=c.fetchone()
                require(type(row) is tuple and len(row)==width and c.fetchone() is None,'exact result row')
            self.mark('SQL_COMMIT' if write else 'SQL_READ_ROLLBACK')
            if write:db.commit()
            else:db.rollback()
        except BaseException:
            try:db.rollback()
            except BaseException:
                self.mark('SQL_ROLLBACK_FAILURE')
                raise
            raise
        finally:
            try:db.close()
            except BaseException:
                self.mark('SQL_CLOSE_FAILURE')
                raise
        self.mark('PROTOCOL_AFTER_SQL')
        return row[0] if width==1 else row

def _evidence_values(s,e):
    require(type(e) is dict and set(e)=={'scope_sha','approval_sha','authorization_id','run_id','attempt'}
            and e['scope_sha']==scope_digest(s) and e['authorization_id']==s['authorization_id']
            and pin_nonzero(e['approval_sha']) and type(e['run_id']) is int and 0<e['run_id']<2**63
            and type(e['attempt']) is int and e['attempt']==1,'claim evidence')
    return tuple(e[k] for k in ('authorization_id','scope_sha','approval_sha','run_id','attempt'))

def claim_pin(s,e):
    return sha(('ANALYTICAL-CLAIM|'+'|'.join(map(str,_evidence_values(s,e)))).encode())

def activation_candidate(s,plan,control_seed,output_seed):
    """Reconcile separately supplied, trusted-source-shaped **metadata**.
    No seed creation, approval, or live activation. All fields must agree.
    """
    check_scope(s)
    require(s['purpose']=='FORMAL_DEV_ANALYSIS' and plan.get('formal_execution_enabled') is False,
            'formal candidate scope')
    e=plan['evidence'];_evidence_values(s,e)
    cap=plan['max_total_bytes']
    require(type(cap) is int and 0<cap<=MAX_OBJECT and pin_nonzero(plan['signer_public']),'Freeze cap/signer')
    require(plan.get('manifest_sha256')==s['dataset_manifest'] and plan.get('adjudication')==s['adjudication']
            and plan.get('input_objects')==64 and plan.get('input_stored_bytes')==3082322,'admitted input')
    common={'authorization_id':s['authorization_id'],'scope_sha':scope_digest(s)}
    require(control_seed==common|{'approval_sha':e['approval_sha'],'freeze_sha':s['freeze_sha'],
                                   'runner_sha':s['runner_sha'],'status':'AUTHORIZED_UNCLAIMED'},
            'Control activation mismatch')
    require(output_seed==common|{'purpose':'FORMAL_DEV_ANALYSIS','active':True,'max_total_bytes':cap},
            'output activation mismatch')
    return {'scope':dict(s),'evidence':dict(e),'cap':cap,'signer_public':plan['signer_public'],
            'claim_head':claim_pin(s,e),'live_enabled':False}

class ControlPortCandidate:
    def __init__(self,activation,call):
        self.a,self.call=activation,call
    def claim(self):
        a=self.a;s=a['scope'];e=a['evidence']
        require(a['live_enabled'] is False and a['claim_head']==claim_pin(s,e),'candidate claim binding')
        got=self.call('analytic_claim',CLAIM,_evidence_values(s,e))
        require(got==a['claim_head'],'claim pin mismatch')
        return got
    def complete(self,verified,dispatch):
        a=self.a;s=a['scope'];e=a['evidence']
        require(a['live_enabled'] is False and dispatch['evidence']==e and dispatch['claim_head']==a['claim_head'],
                'candidate completion binding')
        receipt_body(s,dispatch,verified)
        got=self.call('analytic_finalize',COMPLETE,_evidence_values(s,e)+(a['claim_head'],verified['package_sha256']))
        require(got==verified['package_sha256'],'completion pin mismatch')
        return got

class FormalOutputCandidate:
    """Formal-shaped package contract, not a live entry.
    A role-bound transport is injected separately into each stage.
    Claims are independently reconciled; later stages require signed terminal
    receipt and matching Control state, not merely an existing SQL package.
    """
    def __init__(self,activation,call):
        self.a,self.call=activation,call

    def _scope(self,stage,state,*,terminal=None):
        a=self.a;s=a['scope'];e=a['evidence']
        require(a['live_enabled'] is False and check_scope(s)['purpose']=='FORMAL_DEV_ANALYSIS'
                and a['claim_head']==claim_pin(s,e),'candidate scope')
        expected={**e,'claim_head':a['claim_head'],'status':'CLAIMED','package_sha256':None}
        if stage=='RESULT' and terminal is None:
            require(state==expected,'unverified Control claim')
        else:
            require(type(terminal) is dict and set(terminal)=={'dispatch','verified','raw','pin'},'terminal required')
            d=terminal['dispatch'];v=terminal['verified']
            require(d['evidence']==e and d['claim_head']==a['claim_head'],'terminal claim')
            _control_complete(s,d,state)
            verify_signed_receipt(terminal['raw'],terminal['pin'],receipt_body(s,d,v),a['signer_public'])
        return s,a['cap']

    def _docs_identity(self,s,stage,docs):
        if stage=='RESULT':
            d=docs['result.json'];a=self.a;e=a['evidence'];ctx=d.get('admission',{})
            require(d.get('identity')==s['authorization_id'] and
                    ctx=={'scope_sha':scope_digest(s),'approval_sha':e['approval_sha'],
                          'authorization_id':e['authorization_id'],'run_id':e['run_id'],
                          'claim_head':a['claim_head'],'input_sha256':ctx.get('input_sha256')}
                    and pin_nonzero(ctx.get('input_sha256')),'formal result admission')
        elif stage in ('REVIEW','ANSWERS'):
            d=docs['binding.json' if stage=='REVIEW' else 'answers.json']
            require(d.get('identity')==s['authorization_id'],'formal document identity')

    def publish(self,stage,result,docs,state,*,prior=None,review_packet=None,terminal=None):
        s,cap=self._scope(stage,state,terminal=terminal)
        require(stage!='RESULT' or terminal is None,'terminal result cannot be republished')
        if stage!='RESULT':
            require(type(prior) is dict and prior.get('result_sha256')==terminal['dispatch']['result_sha256'],'terminal result identity')
            if stage=='REVIEW':require(prior==terminal['verified'],'terminal predecessor')
        p=_make_package(s,stage,result,docs,cap,prior=prior,review_packet=review_packet)
        self._docs_identity(s,stage,docs)
        args=(s['authorization_id'],scope_digest(s),result,_previous(s,stage,result,prior),p.manifest,p.doc1)
        pin=(self.call('output_answer',ANSWER,args) if stage=='ANSWERS' else
             self.call('output_publish',PUBLISH,(args[0],args[1],stage,*args[2:],p.doc2)))
        require(pin==p.pin,'publication receipt mismatch')
        return pin

    def verify(self,stage,result,pin,state,*,prior=None,review_packet=None,terminal=None):
        return self.verify_documents(stage,result,pin,state,prior=prior,review_packet=review_packet,terminal=terminal)[0]

    def verify_documents(self,stage,result,pin,state,*,prior=None,review_packet=None,terminal=None):
        s,cap=self._scope(stage,state,terminal=terminal)
        require(stage in ('RESULT','REVIEW','ANSWERS') and pin_nonzero(pin),'read scope')
        if terminal is not None:
            require(result==terminal['dispatch']['result_sha256'],'terminal result identity')
            if stage=='RESULT':require(pin==terminal['dispatch']['package_sha256'],'terminal package identity')
            if stage=='REVIEW':require(prior==terminal['verified'],'terminal predecessor')
        row=self.call('output_verify',VERIFY,(s['authorization_id'],scope_digest(s),stage))
        require(type(row) is tuple and len(row)==4,'missing package')
        p=Package(stage,*row)
        v=_verify_readback(s,stage,result,pin,p,cap,prior=prior,review_packet=review_packet)
        names={'RESULT':('result.json',),'REVIEW':('binding.json','packet.json'),'ANSWERS':('answers.json',)}[stage]
        docs={n:json.loads(b) for n,b in zip(names,(p.doc1,p.doc2))}
        self._docs_identity(s,stage,docs)
        return v,docs

    def delivery(self,verified,state,terminal):
        s,cap=self._scope('REVIEW',state,terminal=terminal)
        require(verified.get('stage')=='REVIEW' and verified.get('scope_sha')==scope_digest(s)
                and verified.get('result_sha256')==terminal['dispatch']['result_sha256']
                and verified.get('review_status')=='PENDING_HUMAN_REVIEW'
                and pin_nonzero(verified.get('package_sha256')) and pin_nonzero(verified.get('packet_sha256')),
                'verified eligible review required')
        row=self.call('output_delivery',DELIVER,(s['authorization_id'],scope_digest(s),verified['package_sha256']))
        require(type(row) is tuple and len(row)==2 and type(row[1]) is bytes and 0<len(row[1])<=cap
                and row[0]==verified['packet_sha256']==sha(row[1]),'packet digest')
        p=json.loads(row[1])
        require(canonical(p)==row[1] and p.get('mode')==s['mode'] and p.get('phase')=='DEV'
                and p.get('experiment')==s['experiment'],'packet identity')
        _packet_shape(p);require(bool(p['panels']),'no eligible packet')
        return p
