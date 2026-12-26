import unittest
from neon_storage_probe import probe, PAYLOAD, ProbeError, PATH_SUFFIX

BASE="https://probe.aws.neon.tech"+PATH_SUFFIX
PUT=BASE+"?synthetic-put"
GET=BASE+"?synthetic-get"

class ProbeTests(unittest.TestCase):
    def test_complete(self):
        calls=[]
        def transport(method,url,body):
            calls.append((method,url,body))
            if url==PUT:return 200,b""
            if url==GET:return 200,PAYLOAD
            return 403,b""
        result=probe(PUT,GET,transport)
        self.assertEqual(result["anonymous"],"DENIED")
        self.assertEqual(result["bytes"],len(PAYLOAD))
        self.assertEqual(calls,[("PUT",PUT,PAYLOAD),("GET",GET,None),("GET",BASE,None)])
    def test_scope_reject_before_any_call(self):
        for pair in [(PUT,GET.replace("aws.neon.tech","evil.example")), (PUT,GET.replace("dev-homologation","other")),
                     (PUT,PUT),(PUT,GET.replace("https:","http:")), (PUT,GET.replace("probe","user@probe"))]:
            with self.assertRaises(ProbeError):
                probe(*pair,lambda *a:self.fail("unexpected request"))
    def test_content_and_access(self):
        for responses in [[(403,b"")],[(200,b""),(200,b"wrong")],[(200,b""),(200,PAYLOAD),(200,PAYLOAD)]]:
            i=iter(responses)
            with self.assertRaises(ProbeError):probe(PUT,GET,lambda *args:next(i))
if __name__ == "__main__":unittest.main()
