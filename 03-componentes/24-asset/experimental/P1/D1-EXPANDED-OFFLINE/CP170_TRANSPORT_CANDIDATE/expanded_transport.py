"""CP170 expanded scope adaptation of CP79/CP89 corrected reader. Offline candidate.

The parent watchdog bounds the entire request, including DNS, TLS handshake,
headers and reads. No ambient proxy, redirect, retry, compression or cookies.
The orchestration adapter is deliberately not enabled by this module.
"""
import http.client
import multiprocessing
import os
import ssl
import tempfile
import time
from pathlib import Path
from urllib.parse import urlsplit
from expanded_real_preparation import bounds_for_url, require
from expanded_source import ContractError
from enum import IntEnum

HOST = "data.binance.vision"
PORT = 443
REQUEST_SECONDS = 45
IO_SECONDS = 10

class Failure(IntEnum):
    WORKER_UNKNOWN = 2
    SCOPE = 10
    DEADLINE = 11
    HTTP_STATUS = 12
    HEADER_FRAMING = 13
    BODY_LENGTH_OR_CAP = 14
    TLS = 15
    IO = 16
    WORKER_OUTPUT = 17
    WATCHDOG = 18
    HTTP_ACCESS_DENIED = 19
    HTTP_NOT_FOUND = 20
    HTTP_RATE_LIMIT = 21
    HTTP_SERVER = 22
    HTTP_REDIRECT = 23

class TransportFault(ContractError):
    def __init__(self, code):
        if type(code) is not Failure:
            code = Failure.WORKER_UNKNOWN
        self.code = code
        super().__init__(code.name)

# Exact allowlist of static messages only. Never emit exception strings.
_STATIC = {
    "request cap":Failure.SCOPE, "fixed origin":Failure.SCOPE,
    "DEV origin/phase/URL scope":Failure.SCOPE, "expanded DEV origin/scope":Failure.SCOPE,
    "request deadline":Failure.DEADLINE, "TLS deadline":Failure.DEADLINE,
    "body deadline":Failure.DEADLINE, "body response/deadline":Failure.DEADLINE,
    "overall acquisition deadline":Failure.DEADLINE,
    "HTTP status":Failure.HTTP_STATUS, "HTTP deadline":Failure.DEADLINE,
    "ambiguous HTTP headers":Failure.HEADER_FRAMING,
    "encoded body":Failure.HEADER_FRAMING, "transfer framing":Failure.HEADER_FRAMING,
    "invalid length":Failure.HEADER_FRAMING,
    "declared length exceeds cap":Failure.BODY_LENGTH_OR_CAP,
    "body cap":Failure.BODY_LENGTH_OR_CAP, "empty or incomplete body":Failure.BODY_LENGTH_OR_CAP,
    "TLS verification":Failure.TLS,
}

def failure_code(exc):
    if type(exc) is TransportFault:return exc.code
    if type(exc) is ContractError and len(exc.args)==1 and type(exc.args[0]) is str:
        return _STATIC.get(exc.args[0], Failure.WORKER_UNKNOWN)
    if isinstance(exc, ssl.SSLError):return Failure.TLS
    if isinstance(exc, TimeoutError):return Failure.DEADLINE
    if isinstance(exc, http.client.HTTPException):return Failure.HEADER_FRAMING
    if isinstance(exc, OSError):return Failure.IO
    return Failure.WORKER_UNKNOWN

def _request_spec(url, cap):
    limit = bounds_for_url(url)
    require(type(cap) is int and 0 < cap <= limit, "request cap")
    p = urlsplit(url)
    require(p.scheme == "https" and p.netloc == HOST and not p.query and not p.fragment
            and not p.username and not p.password and p.path.startswith("/data/spot/monthly/klines/"),
            "fixed origin")
    return p.path, cap

def _direct_get(url, cap, deadline, *, clock=time.monotonic):
    path, cap = _request_spec(url, cap)
    remaining = deadline-clock()
    require(remaining > 0, "request deadline")
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.load_verify_locations(cafile="/etc/ssl/certs/ca-certificates.crt")
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    require(ctx.check_hostname and ctx.verify_mode == ssl.CERT_REQUIRED, "TLS verification")
    # http.client uses direct sockets, no urllib handlers or environment proxies.
    conn = http.client.HTTPSConnection(HOST, PORT, timeout=min(IO_SECONDS,remaining), context=ctx)
    try:
        conn.connect()
        sock = conn.sock
        require(sock is not None and clock() < deadline, "TLS deadline")
        remaining=deadline-clock()
        require(remaining>0,"TLS deadline")
        sock.settimeout(min(IO_SECONDS,remaining))
        conn.request("GET", path, headers={"Accept-Encoding":"identity","Connection":"close",
                                          "User-Agent":"CPS-Asset-Expanded-DEV-preparation/1"})
        resp = conn.getresponse()
        try:
            if resp.status != 200:
                status=resp.status
                code=(Failure.HTTP_ACCESS_DENIED if status in (401,403) else
                      Failure.HTTP_NOT_FOUND if status==404 else
                      Failure.HTTP_RATE_LIMIT if status==429 else
                      Failure.HTTP_SERVER if 500<=status<=599 else
                      Failure.HTTP_REDIRECT if 300<=status<=399 else Failure.HTTP_STATUS)
                raise TransportFault(code)
            require(clock() < deadline, "HTTP deadline")
            # Reject ambiguous lengths or encodings. Transfer-Encoding chunked is allowed
            # only with no Content-Length; HTTPResponse handles framing.
            lengths = resp.headers.get_all("Content-Length") or []
            enc = resp.headers.get_all("Content-Encoding") or []
            transfer = resp.headers.get_all("Transfer-Encoding") or []
            require(len(lengths)<=1 and len(enc)<=1 and len(transfer)<=1, "ambiguous HTTP headers")
            require(not enc or enc[0].strip().lower()=="identity", "encoded body")
            require(not transfer or (transfer[0].strip().lower()=="chunked" and not lengths), "transfer framing")
            declared=None
            if lengths:
                n=lengths[0]
                require(n.isascii() and n.isdecimal() and len(n)<=10, "invalid length")
                declared=int(n);require(0<declared<=cap,"declared length exceeds cap")
            out=bytearray()
            while True:
                remaining=deadline-clock()
                require(remaining>0,"body deadline")
                # HTTPResponse may close its file/socket on the final read when
                # the server sent Connection: close. Do not touch that socket
                # again. A declared length is still checked exactly below.
                if (declared is not None and len(out)==declared) or resp.isclosed():
                    break
                sock.settimeout(min(IO_SECONDS,remaining))
                part=resp.read1(min(65536,cap+1-len(out)))
                require(isinstance(part,bytes) and clock()<deadline,"body response/deadline")
                if not part: break
                out.extend(part)
                require(len(out)<=cap,"body cap")
            require(out and (declared is None or len(out)==declared),"empty or incomplete body")
            return bytes(out)
        finally:
            resp.close()
    finally:
        conn.close()

def _worker(url,cap,seconds,target):
    try:
        data=_direct_get(url,cap,time.monotonic()+seconds)
        # In the isolated parent-created private directory, exclusive file only.
        fd=os.open(target,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
        with os.fdopen(fd,"wb") as f:f.write(data)
    except Exception as exc:
        # Transfer only a finite enum via exit code, never the exception/body.
        raise SystemExit(int(failure_code(exc))) from None

def bounded_get_candidate(url,cap,*,deadline,clock=time.monotonic):
    """Internal candidate adapter. Future runner must validate a signed,
    single-use claim and scope before handing this function to acquisition.
    Not wired to any live workflow in this increment.
    """
    try:
        _request_spec(url,cap)
    except Exception as exc:
        raise TransportFault(failure_code(exc)) from None
    seconds=min(REQUEST_SECONDS,deadline-clock())
    if seconds<=0:raise TransportFault(Failure.DEADLINE)
    with tempfile.TemporaryDirectory(prefix="cps-realdev-") as root:
        target=Path(root)/"body"
        proc=multiprocessing.get_context("spawn").Process(
            target=_worker,args=(url,cap,seconds,str(target)),daemon=True)
        proc.start()
        try:
            proc.join(max(0,min(seconds,deadline-clock())))
            if proc.is_alive():
                proc.terminate();proc.join(2)
                if proc.is_alive():proc.kill();proc.join(2)
                raise TransportFault(Failure.WATCHDOG)
            if proc.exitcode!=0:
                try:code=Failure(proc.exitcode)
                except (ValueError,TypeError):code=Failure.WORKER_UNKNOWN
                raise TransportFault(code)
            if clock()>=deadline:raise TransportFault(Failure.DEADLINE)
            if not target.is_file() or target.is_symlink():raise TransportFault(Failure.WORKER_OUTPUT)
            if not 0<target.stat().st_size<=cap:raise TransportFault(Failure.BODY_LENGTH_OR_CAP)
            data=target.read_bytes()
            if not 0<len(data)<=cap:raise TransportFault(Failure.BODY_LENGTH_OR_CAP)
            if clock()>=deadline:raise TransportFault(Failure.DEADLINE)
            return data
        finally:
            if proc.is_alive():proc.kill();proc.join(2)
            if not proc.is_alive():proc.close()
