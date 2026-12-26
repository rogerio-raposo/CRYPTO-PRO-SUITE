import unittest,json
from neon_global_authority import *
class AuthorityTests(unittest.TestCase):
    def setUp(self):self.x=fixture()
    def verify(self,rows=None,head=None,key=None):return verify(rows if rows is not None else self.x["envelopes"],key or self.x["public_key"],head or self.x["terminal_head"])
    def test_valid(self):self.assertEqual(self.verify()["states"],{"HOM3-ANCHOR-001":"COMPLETE"})
    def test_bad_signature(self):
        a=self.x["envelopes"].copy();env=json.loads(a[0]);env["body"]["phase"]="VAL";a[0]=canonical(env)
        with self.assertRaises(LedgerError):self.verify(a)
    def test_wrong_key_external_head(self):
        with self.assertRaises(LedgerError):self.verify(key=fixture()["public_key"])
        with self.assertRaises(LedgerError):self.verify(head="0"*64)
    def test_rollback_reorder(self):
        with self.assertRaises(LedgerError):self.verify(self.x["envelopes"][:-1])
        with self.assertRaises(LedgerError):self.verify(self.x["envelopes"][::-1])
    def test_interleaved_global_chain(self):
        key=Ed25519PrivateKey.generate()
        pub=key.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw).hex()
        head=GENESIS;rows=[];expiry=int(time.time())+1800
        for seq,(run,act) in enumerate([("HOM3-A","ISSUE"),("HOM3-B","ISSUE"),("HOM3-A","CLAIM"),("HOM3-B","CLAIM"),("HOM3-A","COMPLETE"),("HOM3-B","COMPLETE")],1):
            raw=event(key,seq,head,run,act,expiry,"f"*64 if act=="COMPLETE" else None);rows.append(raw);head=sha(raw)
        self.assertEqual(verify(rows,pub,head)["states"],{"HOM3-A":"COMPLETE","HOM3-B":"COMPLETE"})
        with self.assertRaises(LedgerError):verify(rows[:3],pub,head)
    def test_replay(self):
        with self.assertRaises(LedgerError):self.verify(self.x["envelopes"]+self.x["envelopes"][-1:])
if __name__=="__main__":unittest.main()
