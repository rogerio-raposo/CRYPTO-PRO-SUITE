"""Real HTTPResponse over local socketpair, no external requests, no secrets."""
import http.client, socket, threading, unittest
from unittest.mock import patch, Mock
from real_dev_contract import source_plan
from source_contract import ContractError
import real_dev_transport as old
import real_dev_transport_v2 as new
from diagnostic_codes_v2 import safe_code, RequestProgress

URL=source_plan()[0]["url"]
class LocalConnection(http.client.HTTPConnection):
    def __init__(self, wire):
        super().__init__("test.invalid"); self.wire=wire
    def connect(self):
        self.sock, peer=socket.socketpair()
        def serve():
            with peer:
                buf=b""
                while b"\r\n\r\n" not in buf:
                    part=peer.recv(4096)
                    if not part:return
                    buf+=part
                peer.sendall(self.wire)
        self.thread=threading.Thread(target=serve,daemon=True);self.thread.start()
    def close(self):
        super().close()

def run(module,body,headers=b"Content-Length: 3\r\nConnection: close\r\n",status=b"200 OK",cap=3):
    c=LocalConnection(b"HTTP/1.1 "+status+b"\r\n"+headers+b"\r\n"+body)
    try:
        with patch.object(module.http.client,"HTTPSConnection",return_value=c):
            return module._direct_get(URL,cap,10,clock=lambda:0)
    finally:
        c.close();c.thread.join(timeout=1)

class TransportV2Test(unittest.TestCase):
    def test_exact_original_failure_and_fix(self):
        with self.assertRaises(OSError) as cm: run(old,b"abc")
        self.assertEqual(cm.exception.errno,9)
        self.assertEqual(run(new,b"abc"),b"abc")
    def test_chunked_and_eof(self):
        self.assertEqual(run(new,b"3\r\nabc\r\n0\r\n\r\n",b"Transfer-Encoding: chunked\r\nConnection: close\r\n"),b"abc")
        self.assertEqual(run(new,b"abc",b"Connection: close\r\n"),b"abc")
    def test_reject_truncation_and_oversize(self):
        for body,headers in [(b"ab",b"Content-Length: 3\r\nConnection: close\r\n"),(b"abcd",b"Connection: close\r\n"),(b"abc",b"Content-Length: 4\r\nConnection: close\r\n"),(b"abc",b"Content-Length: 3\r\nContent-Length: 3\r\nConnection: close\r\n"),(b"abc",b"Content-Length: 3\r\nContent-Encoding: gzip\r\nConnection: close\r\n"),(b"3\r\nabc\r\n",b"Transfer-Encoding: chunked\r\nConnection: close\r\n")]:
            with self.subTest(headers=headers):
                with self.assertRaises((ContractError,http.client.HTTPException)):run(new,body,headers)
        with self.assertRaises(ContractError):run(new,b"abc",status=b"302 Found")
    def test_worker_safe_codes(self):
        for exc,code in [(ContractError("HTTP status"),new.Failure.HTTP_STATUS),(OSError(9,"secret"),new.Failure.IO),(TimeoutError("secret"),new.Failure.DEADLINE),(ValueError("secret"),new.Failure.WORKER_UNKNOWN)]:
            with patch.object(new,"_direct_get",side_effect=exc):
                with self.assertRaises(SystemExit) as cm:new._worker(URL,3,10,"never")
                self.assertEqual(cm.exception.code,int(code))
            with patch.object(new.multiprocessing,"get_context") as ctx:
                proc=ctx.return_value.Process.return_value
                proc.is_alive.return_value=False;proc.exitcode=int(code)
                with self.assertRaises(new.TransportFault) as cm:new.bounded_get_candidate(URL,3,deadline=90,clock=lambda:0)
                self.assertEqual(safe_code(cm.exception),"TRANSPORT_"+code.name)
    def test_no_untrusted_message_emission(self):
        self.assertEqual(safe_code(ContractError("checksum/name mismatch")),"ARCHIVE_CHECKSUM_NAME")
        self.assertEqual(safe_code(ContractError("secret URL/body")),"CONTRACT_OTHER")
        self.assertEqual(safe_code(ValueError("secret URL/body")),"UNCLASSIFIED_FAILURE")
    def test_status_and_progress_redaction(self):
        for status,code in [(b"403 Forbidden",new.Failure.HTTP_ACCESS_DENIED),(b"404 Not Found",new.Failure.HTTP_NOT_FOUND),(b"429 Too Many Requests",new.Failure.HTTP_RATE_LIMIT),(b"503 Unavailable",new.Failure.HTTP_SERVER),(b"302 Found",new.Failure.HTTP_REDIRECT)]:
            with self.assertRaises(new.TransportFault) as cm:run(new,b"abc",status=status)
            self.assertEqual(cm.exception.code,code)
        p=RequestProgress(Mock(side_effect=ContractError("secret error body")))
        with self.assertRaises(ContractError) as cm:p(URL+".CHECKSUM",3,deadline=9)
        self.assertEqual(p.event(cm.exception),{"code":"CONTRACT_OTHER","last_attempted_pair":1,"last_attempted_kind":"CHECKSUM"})
        self.assertNotIn("secret",str(p.event(cm.exception)))
    def test_fixed_scope_and_limits(self):
        with self.assertRaises(new.TransportFault) as cm:new.bounded_get_candidate(URL+"?x=1",3,deadline=90,clock=lambda:0)
        self.assertEqual(cm.exception.code,new.Failure.SCOPE)

if __name__=="__main__":unittest.main()
