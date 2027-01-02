"""Loopback TLS/std-lib HTTP tests. No market request, no remote DNS."""
import contextlib, http.server, pathlib, socket, ssl, subprocess, tempfile
import threading, time, unittest
from unittest.mock import patch
import expanded_transport as tr
import expanded_real_preparation as rp

BODY=b"synthetic bytes only\n"*4000
URL=rp.source_plan()[0]["url"]
class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version="HTTP/1.1"
    def log_message(self,*args): pass
    def do_GET(self):
        self.server.requests+=1
        status,headers,body=self.server.response
        self.send_response(status)
        for key,value in headers:self.send_header(key,value)
        self.end_headers()
        try:
            self.wfile.write(body);self.wfile.flush()
        except (BrokenPipeError,ConnectionResetError,ssl.SSLError):pass
        self.close_connection=True

@contextlib.contextmanager
def local_response(response,cert,key):
    srv=http.server.HTTPServer(("127.0.0.1",0),Handler)
    srv.response=response;srv.requests=0
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.load_cert_chain(cert,key)
    srv.socket=ctx.wrap_socket(srv.socket,server_side=True)
    thread=threading.Thread(target=srv.serve_forever,daemon=True);thread.start()
    dial=socket.create_connection;trust=ssl.SSLContext.load_verify_locations
    def loopback(address,*a,**kw):
        assert address==("data.binance.vision",443)
        return dial(("127.0.0.1",srv.server_port),*a,**kw)
    def local_ca(self,*a,**kw):return trust(self,cafile=cert)
    try:
        with patch("socket.create_connection",loopback),patch.object(ssl.SSLContext,"load_verify_locations",local_ca):
            yield srv
    finally:srv.shutdown();srv.server_close();thread.join()

def fixed(body=BODY,declared=None,extra=()):
    return 200,[("Content-Length",str(len(body) if declared is None else declared)),("Connection","close"),*extra],body
def chunked(body):
    return 200,[("Transfer-Encoding","chunked"),("Connection","close")],f"{len(body):x}\r\n".encode()+body+b"\r\n0\r\n\r\n"
def fake_success(url,cap,seconds,target):
    pathlib.Path(target).write_bytes(b"synthetic")
def fake_error(url,cap,seconds,target):
    raise SystemExit(int(tr.Failure.HTTP_ACCESS_DENIED))
def fake_stall(url,cap,seconds,target):
    time.sleep(3)

class TransportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory()
        p=pathlib.Path(cls.temp.name);cls.cert=str(p/"cert.pem");cls.key=str(p/"key.pem")
        subprocess.run(["openssl","req","-x509","-newkey","rsa:2048","-nodes","-days","1","-keyout",cls.key,"-out",cls.cert,"-subj","/CN=data.binance.vision","-addext","subjectAltName=DNS:data.binance.vision"],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()
    def fetch(self,response,cap):
        with local_response(response,self.cert,self.key) as srv:
            result=tr._direct_get(URL,cap,time.monotonic()+5)
            self.assertEqual(srv.requests,1)
            return result
    def rejected(self,response,cap,stage):
        with local_response(response,self.cert,self.key) as srv:
            with self.assertRaises(ValueError) as e:
                tr._direct_get(URL,cap,time.monotonic()+5)
            self.assertEqual(tr.failure_code(e.exception).name,stage)
            self.assertEqual(srv.requests,1)
    def test_close_exact_small(self):
        self.assertEqual(self.fetch(fixed(b"synthetic"),9),b"synthetic")
    def test_close_multi_read_exact_cap(self):
        self.assertEqual(self.fetch(fixed(),len(BODY)),BODY)
    def test_chunked_exact_cap(self):
        self.assertEqual(self.fetch(chunked(BODY),len(BODY)),BODY)
    def test_close_delimited_exact_cap(self):
        self.assertEqual(self.fetch((200,[("Connection","close")],BODY),len(BODY)),BODY)
    def test_truncated(self):
        self.rejected(fixed(b"x",2),2,"BODY_LENGTH_OR_CAP")
    def test_declared_cap(self):
        self.rejected(fixed(b"1234"),3,"BODY_LENGTH_OR_CAP")
    def test_stream_cap(self):
        self.rejected(chunked(b"1234"),3,"BODY_LENGTH_OR_CAP")
    def test_duplicate_length(self):
        self.rejected(fixed(b"x",extra=(("Content-Length","1"),)),10,"HEADER_FRAMING")
    def test_ambiguous_framing(self):
        self.rejected(fixed(b"x",extra=(("Transfer-Encoding","chunked"),)),10,"HEADER_FRAMING")
    def test_encoding_rejected(self):
        self.rejected(fixed(b"x",extra=(("Content-Encoding","gzip"),)),10,"HEADER_FRAMING")
    def test_redirect_no_follow(self):
        self.rejected((302,[("Location","https://example.invalid/"),("Content-Length","0"),("Connection","close")],b""),10,"HTTP_REDIRECT")
    def test_403(self):
        self.rejected((403,[("Content-Length","0"),("Connection","close")],b""),10,"HTTP_ACCESS_DENIED")
    def test_exact_264_scope(self):
        plan=rp.source_plan()
        self.assertEqual(len(plan),132)
        urls=set()
        for r in plan:
            for u,cap in ((r["url"],rp.ZIP_LIMIT),(r["url"]+".CHECKSUM",rp.CHECKSUM_LIMIT)):
                self.assertEqual(tr._request_spec(u,cap)[1],cap)
                urls.add(u)
        self.assertEqual(len(urls),264)
        for foreign in (URL.replace("2021-04","2022-03"),URL.replace("/1h/","/4h/"),URL+"?x=1"):
            with self.assertRaises(ValueError):tr._request_spec(foreign,10)
    def test_scope(self):
        with self.assertRaises(ValueError):tr.bounded_get_candidate(URL.replace("data.binance.vision","example.invalid"),10,deadline=time.monotonic()+5)
    def test_worker_success(self):
        with patch.object(tr,"_worker",fake_success):
            self.assertEqual(tr.bounded_get_candidate(URL,10,deadline=time.monotonic()+5),b"synthetic")
    def test_worker_stage_exit(self):
        with patch.object(tr,"_worker",fake_error):
            with self.assertRaises(ValueError) as e:tr.bounded_get_candidate(URL,10,deadline=time.monotonic()+5)
            self.assertEqual(tr.failure_code(e.exception).name,"HTTP_ACCESS_DENIED")
    def test_worker_watchdog(self):
        with patch.object(tr,"_worker",fake_stall),patch.object(tr,"REQUEST_SECONDS",0.3):
            with self.assertRaises(ValueError) as e:tr.bounded_get_candidate(URL,10,deadline=time.monotonic()+5)
            self.assertEqual(tr.failure_code(e.exception).name,"WATCHDOG")
    def test_worker_output_sanitized(self):
        with tempfile.TemporaryDirectory() as d,patch.object(tr,"_direct_get",side_effect=tr.TransportFault(tr.Failure.HTTP_ACCESS_DENIED)):
            with self.assertRaises(SystemExit) as e:tr._worker(URL,10,1,str(pathlib.Path(d)/"out"))
            self.assertEqual(e.exception.code,int(tr.Failure.HTTP_ACCESS_DENIED))
            self.assertEqual(list(pathlib.Path(d).iterdir()),[])
if __name__=="__main__":unittest.main(verbosity=2)
