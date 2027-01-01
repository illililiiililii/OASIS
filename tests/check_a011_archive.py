"""Re-read A011 staging trees and prepare independent PC inventory lists only.
No output to the staging trees, final archive folders, or any removable device.
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import sys

from check_a011_readback import R3,R4,R5,R6,R7,R8,R9,R10,R11,R12,R13,R14,record,folder
from check_a011_pair import HOME
from oasis61_field import _local,_regular
from oasis91_archive import ROOT,ROLES,CHECKSUMS

MAPS={f'common/map.spd.{i:03}' for i in range(3)}
ANCHOR=HOME/'A010-full119-PC-HOLD/USB/COMMON'
APP={'gd13my/app.hdr','gd13my/app.spd.000','gd13my/install.crc','i30_2013.ver'}


def member(path,key,source):
    if not source or key not in MAPS:
        return _regular(path)
    # Only original read-only map aliases in the four fixed PC staging trees.
    _local(ANCHOR)
    ref=ANCHOR/path.name
    info=path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
            or not info.st_file_attributes & stat.FILE_ATTRIBUTE_READONLY
            or info.st_nlink<2 or not os.path.samestat(info,ref.lstat())):
        raise ValueError('unverified shared map')
    return info


def reread(root,expected,*,source=False):
    root=_local(root)
    dirs={p.as_posix() for key in expected for p in Path(key).parents if p!=Path('.')}
    pending=[root]
    result={}
    while pending:
        for p in pending.pop().iterdir():
            name=p.relative_to(root).as_posix()
            key=name.casefold()
            if key in dirs:
                _regular(p,directory=True)
                dirs.remove(key)
                pending.append(p)
                continue
            if key in result or key not in expected:
                raise ValueError('unexpected or duplicate path')
            info=member(p,key,source)
            with p.open('rb') as f:
                if not os.path.samestat(info,os.fstat(f.fileno())) or info.st_size!=expected[key]['bytes']:
                    raise ValueError('unexpected file or length')
                h=sha256()
                while block:=f.read(1024*1024):
                    h.update(block)
                again=member(p,key,source)
                if (f.tell()!=info.st_size or not os.path.samestat(info,again)
                        or again.st_mtime_ns!=info.st_mtime_ns or h.hexdigest()!=expected[key]['sha256']):
                    raise ValueError('file changed or content mismatch')
            result[key]=(name,h.hexdigest())
    if dirs or result.keys()!=expected.keys():
        raise ValueError('incomplete tree')
    return ''.join(f'{value}  USB/{name}\n' for name,value in sorted(result.values())).encode('utf8')


def compare_sets(items):
    if len(items)!=4:
        raise ValueError('both kits and both restores required')
    first,*others=items
    for other,delta in zip(others,(APP,APP|{'gd13my/install.ini'},APP|{'gd13my/install.ini'}),strict=True):
        if (len(first)!=44 or first.keys()!=other.keys() or
                {k for k in first if first[k]!=other[k]}!=delta):
            raise ValueError('unexpected role difference')
    if {k for k in first if items[2][k]!=items[3][k]}!=APP:
        raise ValueError('ambiguous restore pair')


def review():
    if not __debug__ or sys.argv[1:] not in ([],['--r4'],['--r5'],['--r6'],['--r7'],['--r8'],['--r9'],['--r10'],['--r11'],['--r12'],['--r13'],['--r14']) or _local(ROOT.parent)!=HOME.parent/'astra92':
        raise ValueError('fixed local inventories only')
    version={():R3,('--r4',):R4,('--r5',):R5,('--r6',):R6,('--r7',):R7,('--r8',):R8,('--r9',):R9,('--r10',):R10,('--r11',):R11,('--r12',):R12,('--r13',):R13,('--r14',):R14}[tuple(sys.argv[1:])]
    dest=ROOT.parent/(version+'-inventory-PC-HOLD')
    kits={}
    for restore in (False,True):
        for i,profile in enumerate(('enhanced','base')):
            meta=record(profile,version)
            src=_local(HOME/meta['rollback'] if restore else folder(profile,version))
            role=ROLES[2]+'/'+profile if restore else ROLES[i]
            original=src/'manifest.json'
            _regular(original)
            raw=original.read_bytes()
            pin=meta['rollback_pins' if restore else 'pins'][0]
            assert sha256(raw).hexdigest()==pin
            kits[role]=(src,json.loads(raw)['files'])
    compare_sets([data for _,data in kits.values()])
    lists={}
    report={}
    for role,(src,data) in kits.items():
        sums=reread(src/'USB',data,source=True)
        lists[role]=sums
        report[role]=dict(files=len(data),bytes=sum(r['bytes'] for r in data.values()),
                          list_sha256=sha256(sums).hexdigest())
    if not dest.exists():
        dest.mkdir()
        _local(dest)
        for role,sums in lists.items():
            parent=dest/role
            parent.mkdir(parents=True)
            _local(parent)
            with (parent/CHECKSUMS).open('xb') as f:
                assert f.write(sums)==len(sums)
    _local(dest)
    for role,sums in lists.items():
        path=_local(dest/role)/CHECKSUMS
        _regular(path)
        assert path.read_bytes()==sums
    return dict(version=version,physical=False,release=False,inventory_only=True,
                roles=report,independent_bytes=sum(x['bytes'] for x in report.values()))


if __name__=='__main__':
    print(json.dumps(review(),indent=2))
