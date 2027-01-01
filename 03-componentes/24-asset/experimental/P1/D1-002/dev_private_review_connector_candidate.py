"""Inactive packet-only human review adapter for the existing Neon connector.

Connector is injected; no networking, credentials, admin/default owner role,
arbitrary SQL or public artifacts. Authenticated conversation owner provides
actual CSV in a separately authorized invocation; no automatic answer or lock.
"""
import re
from dev_runtime_candidate import require, ident, pin_nonzero, sha, scope_digest, check_scope
from dev_formal_ports_candidate import DELIVER, ANSWER, VERIFY, FormalOutputCandidate
from dev_formal_hosted_composition_candidate import delivery_stage, render_private_packet, answers_stage, answers_verify_stage

PROJECT='mute-paper-13705620'
BRANCH='br-sweet-star-bmy4pcjp'
DB='cps_asset'
ROLES={'output_delivery':'cps_asset_output_delivery_login',
       'output_answer':'cps_asset_output_answer_login',
       'output_verify':'cps_asset_output_verify_login'}
CHUNK=32768


def _hex(v):
    require(type(v) is str and len(v)%2==0 and re.fullmatch(r'[0-9a-f]*',v) is not None,'connector hex')
    return bytes.fromhex(v)


def _literal(v,n):
    require((ident(v) if n==32 else pin_nonzero(v)) and len(v)==n,'SQL identity')
    return "'"+v+"'"


class ReviewConnectorCandidate:
    def __init__(self,a,verified,role,run_sql):
        s=check_scope(a['scope'])
        require(s['purpose']=='FORMAL_DEV_ANALYSIS' and role in ROLES and
                verified.get('scope_sha')==scope_digest(s) and verified.get('stage')=='REVIEW'
                and verified.get('review_status')=='PENDING_HUMAN_REVIEW'
                and all(pin_nonzero(verified.get(k)) for k in ('package_sha256','packet_sha256','result_sha256')),
                'connector review scope')
        self.a,self.s,self.v,self.role,self.run_sql=a,s,verified,role,run_sql
        self.used=False

    def _one(self,sql):
        d=self.run_sql(project_id=PROJECT,branch_id=BRANCH,database_name=DB,
                       role_name=ROLES[self.role],max_rows=1,sql=sql)
        require(type(d) is dict and type(d.get('data')) is dict,'connector result')
        data=d['data']
        require(data.get('truncated') is False and data.get('totalRowCount')==1 and
                type(data.get('rows')) is list and len(data['rows'])==1
                and type(data['rows'][0]) is dict,'exact connector row')
        return data['rows'][0]

    def _source(self,args):
        require(type(args) is tuple and args[:2]==(self.s['authorization_id'],scope_digest(self.s)),
                'exact connector scope')
        return _literal(args[0],32)+','+_literal(args[1],64)

    def _chunks(self,source,field,*,digest_field=None,expected_pin=None,nullable=False):
        require(field in ('packet','manifest','doc1') and
                digest_field in ('packet_sha','package_sha'),'fixed bytes field')
        # Read exact byte length first in the same fixed function/role. Every
        # chunk checks immutable package identity, length and final content pin.
        row=self._one(f'SELECT {digest_field}::text AS pin,octet_length({field}) AS n FROM '+source)
        require(set(row)=={'pin','n'} and row['pin']==expected_pin and
                type(row['n']) is int and 0<row['n']<=self.a['cap'],'connector bytes bound')
        n=row['n'];out=bytearray()
        for offset in range(1,n+1,CHUNK):
            r=self._one(f"SELECT {digest_field}::text AS pin,octet_length({field}) AS n,"
                        f"encode(substring({field} from {offset} for {CHUNK}),'hex') AS b FROM "+source)
            require(set(r)=={'pin','n','b'} and r['pin']==expected_pin and r['n']==n,'connector chunk identity')
            b=_hex(r['b']);require(len(b)==min(CHUNK,n-offset+1),'connector chunk size')
            out.extend(b)
        require(len(out)==n,'connector complete bytes')
        return bytes(out)

    def __call__(self,role,sql,args):
        require(role==self.role,'connector fixed role')
        key=self._source(args)
        if role=='output_delivery':
            require(sql==DELIVER and args[2:]==(self.v['package_sha256'],),'packet-only delivery')
            src='cps_asset_output.read_packet('+key+','+_literal(args[2],64)+')'
            raw=self._chunks(src,'packet',digest_field='packet_sha',expected_pin=self.v['packet_sha256'])
            require(sha(raw)==self.v['packet_sha256'],'packet digest')
            return self.v['packet_sha256'],raw
        if role=='output_answer':
            require(not self.used and sql==ANSWER and len(args)==6 and
                    args[2:4]==(self.v['result_sha256'],self.v['package_sha256']) and
                    all(type(b) is bytes and 0<len(b)<=self.a['cap'] for b in args[4:]) and
                    sum(map(len,args[4:]))<=self.a['cap'],'single answer publication')
            self.used=True # even ambiguous transport failure is reconciliation, not retry
            h,prior,m,doc=args[2:]
            q='SELECT cps_asset_output.publish_answers('+key+','+_literal(h,64)+','+_literal(prior,64)+",decode('"+m.hex()+"','hex'),decode('"+doc.hex()+"','hex'))::text AS pin"
            r=self._one(q);require(set(r)=={'pin'} and r['pin']==sha(m),'answer receipt')
            return r['pin']
        require(role=='output_verify' and sql==VERIFY and args[2:]==('ANSWERS',),'answers-only readback')
        src="cps_asset_output.read_package("+key+",'ANSWERS')"
        r=self._one('SELECT package_sha::text AS pin,doc2 IS NULL AS no_doc2 FROM '+src)
        require(set(r)=={'pin','no_doc2'} and pin_nonzero(r['pin']) and r['no_doc2'] is True,'answer package')
        m=self._chunks(src,'manifest',digest_field='package_sha',expected_pin=r['pin'])
        b=self._chunks(src,'doc1',digest_field='package_sha',expected_pin=r['pin'])
        require(sha(m)==r['pin'] and len(m)+len(b)<=self.a['cap'],'answer readback')
        return r['pin'],m,b,None


def private_delivery(a,terminal,state,publication,verified,*,anchor,run_sql,authenticated_owner,renderer_identity,renderer_pin):
    require(authenticated_owner()=='rogerio-raposo','authenticated owner required')
    from dev_private_renderer_identity_candidate import verify,render_verified
    verify(renderer_identity,renderer_pin) # before any private packet read
    port=FormalOutputCandidate(a,ReviewConnectorCandidate(a,verified,'output_delivery',run_sql))
    packet=delivery_stage(a,terminal,state,publication,verified,anchor=anchor,delivery=port)
    pdf,csv=render_verified(packet,verified,renderer_identity,renderer_pin)
    return packet,pdf,csv


def private_answers(a,terminal,state,publication,verified,packet,*,anchor,run_sql,authenticated_submission,
                    independently_authorized):
    require(independently_authorized() is True,'separate owner submission authorization')
    writer=FormalOutputCandidate(a,ReviewConnectorCandidate(a,verified,'output_answer',run_sql))
    ans=answers_stage(a,terminal,state,publication,verified,packet,anchor=anchor,
                      authenticated_submission=authenticated_submission,writer=writer)
    reader=FormalOutputCandidate(a,ReviewConnectorCandidate(a,verified,'output_verify',run_sql))
    proof=answers_verify_stage(a,terminal,state,publication,verified,packet,ans,anchor=anchor,reader=reader)
    return ans,proof
