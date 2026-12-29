import unittest
from unittest.mock import Mock
import production_ports as p
import production_stages as s
import lifecycle_candidate as life
from source_contract import ContractError
class PortsTest(unittest.TestCase):
    def test_bind_role_sets_no_io(self):
        m=Mock()
        sets={"admin_seed":{"api"},"issue":{"api","pg","signer"},"execute":{"api","pg","aws","transport"},
              "verify":{"api","pg","aws"},"sign":{"api","signer","run_metadata"},"publish":{"api","run_metadata"},
              "finish":{"api","pg","run_metadata"}}
        for stage,expected in sets.items():self.assertEqual(set(p.bind(stage,request=m)),expected)
        m.assert_not_called()
        with self.assertRaises(ContractError):p.bind("admin_write",request=m)
    def test_git_route_and_nonforce(self):
        m=Mock();ro=p.anchor_api("verify",m);wr=p.anchor_api("publish",m)
        route=life.ROUTE+"/git/refs/heads/"+life.BRANCH
        for op in (lambda:ro("PATCH",route,{"sha":"a"*40,"force":False}),lambda:wr("PATCH",route,{"sha":"a"*40,"force":True}),
                 lambda:wr("POST",life.ROUTE+"/git/trees",{"base_tree":"a"*40,"tree":[{"path":"real-dev/genesis.json"}]}),
                 lambda:wr("GET",life.ROUTE+"/contents/../secrets?ref="+"a"*40,None)):
            with self.assertRaises(ContractError):op()
        m.assert_not_called()
        wr("PATCH",route,{"sha":"a"*40,"force":False});m.assert_called_once_with("PATCH","/"+route,{"sha":"a"*40,"force":False})
    def test_stage_metadata_binding(self):
        ctx=s.RunContext("a"*40,123,"b"*64)
        run={"id":123,"run_attempt":1,"event":"workflow_dispatch","head_sha":ctx.runner_sha,"head_branch":life.RUNNER_BRANCH,"path":life.WORKFLOW,"repository":{"full_name":life.REPO}}
        jobs=[dict(name=n,id=i,run_id=123,head_sha=ctx.runner_sha,status="completed" if n!="publisher" else "in_progress",conclusion="success" if n!="publisher" else None) for i,n in enumerate(sorted({"offline","authority","executor","verifier","signer","publisher"}),1)]
        def read(method,path,body):
            self.assertEqual(method,"GET");self.assertIsNone(body)
            return {"jobs":jobs,"total_count":len(jobs)} if "attempts/1/jobs" in path else run
        got=p.metadata_reader("publish",read)(ctx)
        self.assertEqual(got[0],run)
        next(j for j in jobs if j["name"]=="signer")["conclusion"]="failure"
        with self.assertRaises(ContractError):p.metadata_reader("publish",read)(ctx)
