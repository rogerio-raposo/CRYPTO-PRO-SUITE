import unittest, os, tempfile, subprocess
from pathlib import Path
from unittest.mock import patch,Mock
import probe
class Tests(unittest.TestCase):
 def test_context(self):
  e={"GITHUB_REPOSITORY":probe.REPO,"GITHUB_REF":probe.REF,"GITHUB_EVENT_NAME":"workflow_dispatch","GITHUB_RUN_ATTEMPT":"1","GITHUB_SHA":"a"*40,"EXPECTED_RUNNER_SHA":"a"*40,"GITHUB_RUN_ID":"123"}
  with patch.dict(os.environ,e,clear=True): self.assertEqual(probe.context(),"123")
  for k,v in [("GITHUB_REF","refs/heads/main"),("GITHUB_RUN_ATTEMPT","2"),("EXPECTED_RUNNER_SHA","b"*40),("GITHUB_RUN_ID","../foo")]:
   with patch.dict(os.environ,e|{k:v},clear=True),self.assertRaises(ValueError): probe.context()
 def test_denial_requires_exact_error(self):
  with patch.object(probe.subprocess,"run",return_value=Mock(returncode=1,stderr=b"timeout")):
   with self.assertRaises(ValueError): probe.call(["cmd"],denial=b"42501")
  with patch.object(probe.subprocess,"run",return_value=Mock(returncode=1,stderr=b"42501")): self.assertEqual(probe.call(["cmd"],denial=b"42501"),b"")
  with patch.object(probe.subprocess,"run",return_value=Mock(returncode=0,stderr=b"42501")):
   with self.assertRaises(ValueError): probe.call(["cmd"],denial=b"42501")
 def test_login_requires_tls(self):
  u=probe.ROLES["authority"][1]
  identity=u+"|"+u+"|cps_asset|false"
  with patch.object(probe,"pg",side_effect=[identity,"SSL connection (protocol: TLSv1.3, cipher: test)"]): probe.login("authority")
  with patch.object(probe,"pg",side_effect=[identity,"not TLS"]):
   with self.assertRaises(ValueError): probe.login("authority")
 def test_s3_pin(self):
  with patch.dict(os.environ,{"REALDEV_DEV_S3_RW_JSON":'{"AWS_ENDPOINT_URL_S3":"https://bad","AWS_REGION":"us-east-1","AWS_ACCESS_KEY_ID":"a","AWS_SECRET_ACCESS_KEY":"b"}'}):
   with self.assertRaises(ValueError): probe.aws("RW",["s3api"])
 def test_signature_positive_and_tamper(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d); p=root/"priv"; p.write_bytes(subprocess.check_output(["openssl","genpkey","-algorithm","ED25519","-outform","DER"]))
   pub=subprocess.check_output(["openssl","pkey","-inform","DER","-in",str(p),"-pubout","-outform","DER"])[-32:].hex()
   with patch.object(probe,"PUB",pub),patch.dict(os.environ,{"REALDEV_SIGNING_PKCS8_HEX":p.read_bytes().hex(),"GITHUB_OUTPUT":str(root/"output")}):
    probe.signature("123")
    sig=(root/"output").read_text().strip().split("=",1)[1]
    probe.verify_signature("123",sig)
    with self.assertRaises(ValueError): probe.verify_signature("124",sig)
 def test_key(self):
  self.assertEqual(probe.key("123"),"homologation/cp62/123/probe.txt")
  self.assertNotEqual(probe.payload("123"),probe.payload("456"))
if __name__=="__main__":unittest.main()
