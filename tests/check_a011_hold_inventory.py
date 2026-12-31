"""Read-only .061 HOLD preflight. Do not stage an installer or create a release."""
from hashlib import sha256
import json
import os
from pathlib import PurePosixPath
import shutil
import sys

from check_a011_hold_kits import backup,plan,GUIDE,GUIDE_SHA,BUILD,R13,ROLES13,CHECKSUMS
from check_a011_wim import (NAMES,DEST,authorized,EMPTY_HASH,EMPTY_PATHS,unique_size,
                            _local,_regular,program,verify,stream_hash)


def described(data):
    return len(data),sha256(data).hexdigest()


def directories(files):
    return {p.as_posix() for name in files for p in PurePosixPath(name).parents if p.parts}


def summary(files):
    unique_size(files)
    return ''.join(f'{h}  {key}\n' for key,(_,h) in sorted(files.items())).encode('utf8')


def inspect_tree(root,expected,extra_dirs=()):
    """Exact paths, directory types, and contents. No links or unlisted items."""
    _local(root)
    left=expected.copy()
    dirs=directories(left)|set(extra_dirs)
    stack=[root]
    while stack:
        for path in stack.pop().iterdir():
            key=path.relative_to(root).as_posix()
            if key in dirs:
                _regular(path,directory=True)
                dirs.remove(key)
                stack.append(path)
                continue
            if key not in left:raise ValueError('unknown member')
            size,pin=left.pop(key)
            info=_regular(path)
            if info.st_size!=size:raise ValueError('wrong length')
            with path.open('rb') as stream:
                if not os.path.samestat(info,os.fstat(stream.fileno())):raise ValueError('member replaced')
                stream_hash(stream,(size,pin))
                final=_regular(path)
                if not os.path.samestat(info,final) or info.st_mtime_ns!=final.st_mtime_ns:
                    raise ValueError('member changed')
    if dirs or left:raise ValueError('missing member')


def expected():
    """Compute the future inventory from source pins, not the destination tree."""
    items={backup.LABEL:described(backup.WARNING)}
    for role,(src,files,listing,paths) in plan().items():
        assert role in ROLES13 and len(files)==len(paths)==44
        items[role+'/'+CHECKSUMS]=described(listing)
        found=set()
        for key,(name,h) in paths.items():
            spec=files[key]
            assert h==spec['sha256']
            target=role+'/USB/'+name
            if spec['bytes']==0:
                p=src/name
                _local(p.parent)
                assert target in EMPTY_PATHS and h==EMPTY_HASH and _regular(p).st_size==0
                assert p.read_bytes()==b''
                found.add(target)
            items[target]=spec['bytes'],h
        assert len(found)==3
    kits=backup.sources()
    backup.inventory(backup.ROOT,kits)
    guide=_local(DEST/NAMES[6])/GUIDE
    _regular(guide)
    data=guide.read_bytes()
    assert sha256(data).hexdigest()==GUIDE_SHA
    for role,files in zip(NAMES[3:7],(backup.full_app(),kits['04-Gate0'],kits['05-SW-AAC'],
                                     {GUIDE:data}),strict=True):
        for path,data in files.items():
            items[role+'/'+path]=described(data)
        items[role+'/'+CHECKSUMS]=described(backup.manifest(files))
    assert len(items)==154 and {k for k,v in items.items() if not v[0]}==EMPTY_PATHS
    return items


def fixture():
    sample=_local(DEST.parent/'a011-r13-wim-empty1')
    data={k:(0,EMPTY_HASH) for k in EMPTY_PATHS}
    for role in ROLES13:
        data[role+'/USB/dummy.bin']=described(b'test')
    inspect_tree(sample/'sample',data)
    result=verify(program(),sample/'empty.wim',data,directories(data))
    assert result['sha256']=='5961cc4161a08160f71943e01557a8d14b1e8f90135e512b8acaa42f16cfb5a2'
    return result


def preflight():
    if not __debug__ or sys.argv[1:] not in ([],['--with-evidence']) or not authorized(DEST.parent):
        raise ValueError('local PC HOLD preflight only')
    data=expected()
    scope='roles 01-07 and label only, 01 and 02 manifest projection, no final archive'
    if sys.argv[1:]:
        from check_a011_hold_snapshot import plan as evidence,specs
        additions=specs(evidence())
        assert len(additions)==41 and not data.keys() & additions.keys()
        data.update(additions)
        scope='roles 01-07, 09 snapshot and label, 01 and 02 manifest projection, no final archive'
    later={k:v for k,v in data.items() if k.split('/')[0] in NAMES[:2]}
    here={k:v for k,v in data.items() if k not in later}
    inspect_tree(DEST,here,NAMES)
    proof=fixture()
    available=shutil.disk_usage(DEST.parent).free
    remaining=sum(n for n,_ in later.values())
    archive=unique_size(data)
    return dict(version=R13,physical=False,release=False,complete=False,build_record=BUILD,
                scope=scope,
                checked_existing_files=len(here),projected_files=len(later),empty_paths=len(EMPTY_PATHS),
                role_counts=[sum(k.startswith(role+'/') for k in data) for role in NAMES],
                expected_list_sha256=sha256(summary(data)).hexdigest(),fixture=proof,
                available=available,independent_bytes_remaining=remaining,
                unique_payload_bytes=archive,margin_before_tests_reports_and_overhead=
                available-(16<<30)-remaining-archive)


if __name__=='__main__':print(json.dumps(preflight(),indent=2))
