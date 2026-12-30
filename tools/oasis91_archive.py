"""Prepare and recheck PC-only diagnostic and benchmark folders. No volume I/O."""
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import sys

from oasis61_field import _local, _regular
from oasis87_media import WORK, DIR, kit

ROOT = WORK/'astra92'/'PC-Packages'
ROLES = ('01-Enhanced', '02-Base-PC-only', '03-Restore', '04-Gate0',
         '05-SW-AAC', '06-Field-Guide')
CHECKSUMS = 'SHA256SUMS.txt'


def sources():
    result = {role:{} for role in ROLES[3:5]}
    for stage in ('G1','SW','AAC'):
        files,log = kit(stage)
        role = ROLES[3] if stage=='G1' else ROLES[4]
        prefix = '' if stage=='G1' else stage+'/'
        if not files or log not in files:
            raise ValueError('missing initial log')
        for name,data in files.items():
            if Path(name).name!=name or not data:
                raise ValueError('invalid source')
            result[role][prefix+'USB/'+DIR+'/'+name] = data
    return result


def manifest(files):
    return ''.join(f'{sha256(data).hexdigest()}  {key}\n'
                   for key,data in sorted(files.items())).encode('utf-8')


def verify(folder,expected):
    """Check the exact tree against independently validated PC inputs, not its own manifest."""
    root = _local(folder)
    payload = {**expected,CHECKSUMS:manifest(expected)}
    paths = set(payload)
    dirs = {p.as_posix() for key in paths for p in Path(key).parents if p!=Path('.')}
    todo = [root]
    while todo:
        parent = todo.pop()
        for p in parent.iterdir():
            key = p.relative_to(root).as_posix()
            if key in dirs:
                _regular(p,directory=True)
                dirs.remove(key)
                todo.append(p)
                continue
            if key not in paths:
                raise ValueError('unexpected archive entry')
            info = _regular(p)
            data = payload[key]
            with p.open('rb') as f:
                if (not os.path.samestat(info,os.fstat(f.fileno())) or info.st_size!=len(data)
                        or f.read(len(data)+1)!=data or not os.path.samestat(info,_regular(p))):
                    raise ValueError('archive mismatch')
            paths.remove(key)
    if paths or dirs:
        raise ValueError('missing archive entry')
    return dict(files=len(expected),bytes=sum(map(len,expected.values())),
                manifest_sha256=sha256(payload[CHECKSUMS]).hexdigest())


def run(action):
    if action not in ('prepare','verify') or not __debug__:
        raise ValueError('checked PC folders only')
    parent = _local(ROOT.parent)
    if parent.resolve()!=parent or parent!=Path(__file__).resolve().parents[2]/'Workspace'/'astra92':
        raise ValueError('wrong workspace')
    verified = sources()
    if action=='prepare':
        if shutil.disk_usage(parent).free<=14<<30:
            raise ValueError('storage hold')
        ROOT.mkdir()
        _local(ROOT)
        for role,files in verified.items():
            folder = ROOT/role
            folder.mkdir()
            for name,data in [*sorted(files.items()),(CHECKSUMS,manifest(files))]:
                p = folder/name
                for d in reversed(p.parents):
                    if d.is_relative_to(folder) and d!=folder:
                        d.mkdir(exist_ok=True)
                        _local(d)
                with p.open('xb') as out:
                    if out.write(data)!=len(data):
                        raise OSError('short archive write')
    _local(ROOT)
    for p in ROOT.iterdir():
        if p.name not in ROLES:
            raise ValueError('unassigned package')
        _local(p)
    return dict(physical=False,scope='diagnostics and benchmarks only',
                checked={role:verify(ROOT/role,files) for role,files in verified.items()})


if __name__=='__main__':
    action, = sys.argv[1:]
    print(json.dumps(run(action),indent=2))
