import json,os,unittest
from unittest.mock import patch,Mock
import runtime_bridge as b
from source_contract import ContractError
class BridgeTest(unittest.TestCase):
    def test_pg_roles(self):
        with patch.object(b.probe,"pg",return_value="ok") as p:
            self.assertEqual(b.pg("claim","SELECT 1;"),"ok")
            p.assert_called_once_with("claim","SELECT 1;")
            with self.assertRaises(ContractError):b.pg("admin","SELECT 1;")
    def test_aws_modes(self):
        with patch.object(b.probe,"aws",return_value=b"{}") as aws:
            args=["s3api","put-object","--bucket",b.probe.BUCKET]
            self.assertEqual(b.aws("RW",args),b"{}")
            with self.assertRaises(ContractError):b.aws("RO",args)
            with self.assertRaises(ContractError):b.aws("RW",["s3api","put-object","--bucket","other"])
            self.assertEqual(aws.call_count,1)
    def test_bounded_get_command(self):
        sec=dict(AWS_ENDPOINT_URL_S3=b.probe.S3,AWS_ACCESS_KEY_ID="test",AWS_SECRET_ACCESS_KEY="fake",AWS_REGION="us-east-1")
        args=["s3api","get-object","--bucket",b.probe.BUCKET,"--range","bytes=0-8","test"]
        with patch.dict(os.environ,{"REALDEV_DEV_S3_RO_JSON":json.dumps(sec)}),patch.object(b.subprocess,"run") as run:
            run.return_value=Mock(returncode=0,stdout=b"{}")
            self.assertEqual(b.aws("RO",args),b"{}")
            self.assertEqual(run.call_args.kwargs["timeout"],35)
            with patch.object(b.resource,"setrlimit") as limit:
                run.call_args.kwargs["preexec_fn"]()
                limit.assert_called_once_with(b.resource.RLIMIT_FSIZE,(9,9))
            with self.assertRaises(ContractError):b.aws("RW",args)
            self.assertEqual(run.call_count,1)
    def test_inert(self):
        with self.assertRaises(ContractError):b.candidate_main()
        self.assertEqual(len(b.code_digest()),64)
