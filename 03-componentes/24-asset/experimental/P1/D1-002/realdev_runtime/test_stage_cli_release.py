import unittest,os
from pathlib import Path
from unittest.mock import patch
import stage_cli_release as rel
import lifecycle_candidate as life
from source_contract import ContractError
class ReleaseTest(unittest.TestCase):
    def setUp(self):
        self.env=dict(GITHUB_JOB="offline",GITHUB_REPOSITORY=life.REPO,GITHUB_REF="refs/heads/"+life.RUNNER_BRANCH,
            GITHUB_EVENT_NAME="workflow_dispatch",GITHUB_RUN_ATTEMPT="1",GITHUB_WORKFLOW_REF=life.REPO+"/"+life.WORKFLOW+"@refs/heads/"+life.RUNNER_BRANCH,
            GITHUB_RUN_ID="123",GITHUB_SHA="1"*40,EXPECTED_RUNNER_SHA="1"*40,GITHUB_ACTOR="rogerio-raposo",GITHUB_TRIGGERING_ACTOR="rogerio-raposo")
    def test_context(self):
        self.assertEqual(rel.context("offline",self.env,"2"*64).github_run_id,123)
        for patch_env in ({"GITHUB_ACTOR":"other"},{"GITHUB_TRIGGERING_ACTOR":"other"},{"EXPECTED_RUNNER_SHA":"3"*40},{"GITHUB_RUN_ATTEMPT":"2"},{"GITHUB_EVENT_NAME":"push"},{"GITHUB_REF":"refs/heads/main"}):
            with self.assertRaises(ContractError):rel.context("offline",self.env|patch_env,"2"*64)
    def test_inactive_without_approval(self):
        with patch.object(rel,"code_digest",return_value="2"*64),patch.dict(os.environ,self.env,clear=True),patch.object(rel.ports,"bind") as bind,patch.object(rel.ports,"github_request") as req:
            with self.assertRaises(ContractError):rel.main("offline","precheck")
            bind.assert_not_called();req.assert_not_called()
    def test_digest_binds_deployed_workflow(self):
        f=Path(__file__).with_name("release_workflow.yml")
        if not f.is_file():f=rel.ROOT.parents[5]/life.WORKFLOW
        self.assertEqual(len(rel.code_digest(rel.ROOT,f)),64)
if __name__=="__main__":unittest.main()
