import copy, subprocess, tempfile, unittest
from pathlib import Path
import protocol as p
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as d:
            k=Path(d)/"k.der";subprocess.run(["openssl","genpkey","-algorithm","Ed25519","-outform","DER","-out",str(k)],check=True,capture_output=True)
            cls.key=k.read_bytes().hex()
            cls.pub=subprocess.run(["openssl","pkey","-inform","DER","-in",str(k),"-pubout","-outform","DER"],check=True,capture_output=True).stdout[-32:].hex()
        cls.s=p.make_scope("SYNTH-INT-TEST","a"*32,"b"*64,"c"*40,cls.pub)
        cls.pairs=p.plan(Path(__file__).with_name("plan.json"))
        cls.now=1798520000;cls.grant=p.sign(p.grant_body(cls.s,cls.now),cls.key,cls.pub)
        cls.g=p.check_grant(cls.s,cls.grant,cls.now);cls.c=p.claim_head(cls.s,cls.g)
        cls.files,cls.m=p.materialize(cls.s,cls.g,cls.c,cls.pairs)
    def test_positive(self):
        self.assertEqual(len(self.files),249);self.assertEqual(p.verify_files(self.s,self.g,self.c,self.pairs,self.files),self.m)
        h=p.sha(p.canon(self.m));r=p.sign(p.terminal_body(self.s,self.g,self.c,h),self.key,self.pub)
        self.assertEqual(p.check_terminal(self.s,self.g,self.c,h,r),p.sha(p.canon(r)))
    def test_scope(self):
        for k,v in [("phase","VAL"),("mode","REAL"),("authorization",True),("seed_git_sha","d"*40),("scope_sha","0"*64)]:
            with self.subTest(k=k),self.assertRaises(ValueError):p.check_scope(self.s|{k:v})
    def test_signature(self):
        for k,v in [("phase","HOLDOUT"),("authorization",True),("run_id","f"*32),("expires",self.now+100000)]:
            with self.subTest(k=k),self.assertRaises(ValueError):p.check_grant(self.s,{"body":self.grant["body"]|{k:v},"signature":self.grant["signature"]},self.now)
        with self.assertRaises(ValueError):p.check_grant(self.s,self.grant,self.now+3600)
        with self.assertRaises(ValueError):p.sign(self.grant["body"],self.key,"0"*64)
    def test_inventory(self):
        n=next(iter(self.files))
        for obj in [{k:v for k,v in self.files.items() if k!=n},self.files|{"extra":b"x"},self.files|{n:self.files[n]+b"x"},self.files|{"manifest.json":b"{}"}]:
            with self.assertRaises(ValueError):p.verify_files(self.s,self.g,self.c,self.pairs,obj)
    def test_signed_wrong_scope(self):
        bad=p.sign(self.grant["body"]|{"authorization":True},self.key,self.pub)
        with self.assertRaises(ValueError):p.check_grant(self.s,bad,self.now)
if __name__=="__main__":unittest.main(verbosity=2)
