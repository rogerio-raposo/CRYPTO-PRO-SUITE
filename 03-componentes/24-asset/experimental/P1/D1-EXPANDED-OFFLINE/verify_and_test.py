"""Offline reproducibility. Requires already materialized pinned source and HEAD metadata."""
import argparse, hashlib, json, os, subprocess, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--runner',type=Path,required=True)
    p.add_argument('--metadata',type=Path,required=True)
    a=p.parse_args();root=a.runner.resolve();metadata=a.metadata.resolve()
    lock=json.loads((HERE/'pinned_sources.json').read_text())
    for name,expected in lock['files'].items():
        actual=hashlib.sha256((root/name).read_bytes()).hexdigest()
        if actual!=expected:raise SystemExit('Source mismatch: '+name)
    print(f"Pinned source checks: {len(lock['files'])}/{len(lock['files'])}",flush=True)
    fixture=next(x for x in lock['files'] if x.endswith('P1_D1_002_SYNTHETIC_FIXTURE_SPEC.json'))
    env=dict(os.environ,PYTHONPATH=os.pathsep.join([str(HERE)]+[str(root/x) for x in lock['python_roots']]),CPS_FIXTURE_SPEC=str(root/fixture),CPS_METADATA_DIR=str(metadata),PYTHONDONTWRITEBYTECODE='1')
    return subprocess.call([sys.executable,'-m','unittest','discover','-s',str(HERE),'-p','test*.py','-v'],cwd=HERE,env=env)
if __name__=='__main__':sys.exit(main())
