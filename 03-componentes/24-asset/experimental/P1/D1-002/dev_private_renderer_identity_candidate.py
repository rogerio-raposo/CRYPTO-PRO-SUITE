"""Measured private local renderer identity, not a downloadable wheel lock.
No dependency installation, network, or external file delivery. If the actual
executor differs, fail closed and reconcile before rendering private data.
"""
import hashlib
import importlib.metadata as md
import json
import platform
import sys
from pathlib import Path
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name


def _hash_file(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()


def _canonical(d):
    return (json.dumps(d,sort_keys=True,separators=(',',':'))+'\n').encode()


def installed_identity():
    pending=['matplotlib'];packages={}
    while pending:
        name=canonicalize_name(pending.pop())
        if name in packages:continue
        d=md.distribution(name);files=d.files
        if not files:raise ValueError('missing renderer file roster')
        roster={}
        for p in sorted(files,key=str):
            if str(p).endswith('.pyc'):continue # generated, not source
            f=d.locate_file(p)
            if not f.is_file():raise ValueError('missing renderer source')
            roster[str(p)]=_hash_file(f)
        packages[name]={'version':d.version,'files':len(roster),'bytes_roster_sha256':hashlib.sha256(_canonical(roster)).hexdigest()}
        for req in d.requires or []:
            r=Requirement(req)
            if r.marker is None or r.marker.evaluate({'extra':''}):
                pending.append(r.name)
    return {'status':'LOCAL_INSTALLED_RENDERER_IDENTITY_NOT_WHEEL_LOCK',
            'python':sys.version,'platform':sys.platform,'machine':platform.machine(),
            'python_executable_sha256':_hash_file(Path(sys.executable).resolve()),
            'packages':packages}


def verify(raw,pin):
    if type(raw) is not bytes or hashlib.sha256(raw).hexdigest()!=pin:
        raise ValueError('renderer identity pin')
    d=json.loads(raw)
    if _canonical(d)!=raw or installed_identity()!=d:raise ValueError('local renderer identity drift')
    return d


def render_verified(packet,verified,raw,pin):
    verify(raw,pin)
    from dev_formal_hosted_composition_candidate import render_private_packet
    return render_private_packet(packet,verified)
