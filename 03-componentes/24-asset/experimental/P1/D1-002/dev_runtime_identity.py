"""Exact bundle identity candidate, before credential use; stdlib only.

No checkout or dependency installation by this module. A future hosted stage
must use externally pinned inventory and runner SHA, explicit source directories,
hash-required wheel installation, no untracked executable sources, and record
actual image/tool versions. This is not a formal Execution Freeze.
"""
import hashlib
import json
import re
from pathlib import Path
from importlib.metadata import version

def canonical(obj):
    return (json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=False)+'\n').encode()

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def require(x,msg):
    if not x:raise ValueError(msg)

def measure(manifest,expected_pin,root,runner_sha,*,version_reader=version):
    require(type(manifest) is bytes and sha(manifest)==expected_pin,'inventory pin')
    d=json.loads(manifest)
    require(canonical(d)==manifest and d.get('status')=='CANDIDATE_NOT_EXECUTION_FREEZE' and
            re.fullmatch(r'[0-9a-f]{40}',runner_sha) and runner_sha!='0'*40,'identity shape')
    root=Path(root).resolve()
    paths=d['files']; require(type(paths) is dict and paths,'file inventory')
    for name,pin in paths.items():
        f=root/name
        require(not Path(name).is_absolute() and '..' not in Path(name).parts and
                f.resolve()==f and f.is_file() and
                re.fullmatch(r'[0-9a-f]{64}',pin) and sha(f.read_bytes())==pin,
                'source byte identity')
    expected={x for x in paths if x.endswith('.py')}
    actual=set()
    for dirname in d['python_roots']:
        rel=Path(dirname);base=root/rel
        require(not rel.is_absolute() and '..' not in rel.parts and base.resolve()==base
                and base.is_dir(),'python root')
        actual.update(str(f.relative_to(root)) for f in base.glob('*.py'))
        require(not any(f.is_symlink() or f.is_dir() for f in base.glob('*.py')),'python path')
    require(actual==expected,'exact Python source roster')
    for package,pin in d['core_versions'].items():
        require(version_reader(package)==pin,'core dependency version')
    require(d['config_path'] in paths and d['lock_path'] in paths,'config/dependency roster')
    return {'runner_sha':runner_sha,'code_sha':sha(canonical(paths)),
            'config_sha':paths[d['config_path']],
            'dependencies_sha':paths[d['lock_path']]}
