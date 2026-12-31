"""Read-only R7 inventory review. No removable drive or publication path."""
from hashlib import sha256
import json
from pathlib import PurePosixPath
import shutil
import sys

from check_a011_archive import APP,HOME,ROOT,ROLES,CHECKSUMS,_local,_regular,record,R6,R7
from check_a011_readback import DOC
from oasis91_archive import run as kits


INVENTORY='9ee5216152e330d4f4f9834c44aea9dd03959e8212c8885a95b432a7756f6e43'


def parse(raw,expected):
    result={}
    for line in raw.decode('utf8').splitlines():
        value,sep,path=line.partition('  USB/')
        key=path.casefold()
        if (not sep or not path or '\\' in path or ':' in path or
                PurePosixPath(path).is_absolute() or
                any(p in ('','.','..') for p in path.split('/')) or
                key in result or key not in expected or value!=expected[key]['sha256']):
            raise ValueError('inventory member mismatch')
        result[key]=(path,value)
    if len(result)!=44 or result.keys()!=expected.keys():
        raise ValueError('incomplete inventory')
    return result


def changes(previous,current,restore):
    if (len(previous)!=44 or previous.keys()!=current.keys() or
            any(previous[k][0]!=current[k][0] for k in previous)):
        raise ValueError('unexpected path change')
    delta={k for k in previous if previous[k]!=current[k]}
    if delta!=(set() if restore else APP):
        raise ValueError('unexpected role changes')
    return sorted(delta)


def inputs(role,edition,version,restore):
    data=record(edition,version)
    src=_local(HOME/(data['rollback'] if restore else version+'-'+edition+'-PC-HOLD'))
    path=src/'manifest.json'
    _regular(path)
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==data['rollback_pins' if restore else 'pins'][0]
    listing=_local(ROOT.parent/(version+'-inventory-PC-HOLD')/role)/CHECKSUMS
    _regular(listing)
    content=listing.read_bytes()
    files=json.loads(raw)['files']
    return parse(content,files),sha256(content).hexdigest(),sum(x['bytes'] for x in files.values()),len(content)


def review():
    if not __debug__ or ROOT.parent!=HOME.parent/'astra92':
        raise ValueError('fixed local workspace only')
    raw=(DOC/'oasis91/a011-r7-inventory.json').read_bytes().replace(b'\r\n',b'\n')
    assert sha256(raw).hexdigest()==INVENTORY
    plan=json.loads(raw)
    assert plan['version']==R7 and plan['inventory_only'] and not plan['physical'] and not plan['release']
    total=lists=0
    result={}
    for restore in (False,True):
        for i,edition in enumerate(('enhanced','base')):
            role=ROLES[2]+'/'+edition if restore else ROLES[i]
            previous=inputs(role,edition,R6,restore)[0]
            current,pin,count,length=inputs(role,edition,R7,restore)
            assert plan['roles'][role]==dict(files=44,bytes=count,list_sha256=pin)
            result[role]=changes(previous,current,restore)
            total+=count
            lists+=length
    assert total==plan['independent_bytes'] and result.keys()==plan['roles'].keys()
    other=kits('verify')
    assert not other['physical']
    free=shutil.disk_usage(ROOT.parent).free
    return dict(physical=False,release=False,version=R7,prior=R6,changed=result,
                existing_pc_kits=other,independent_payload_bytes=total,list_bytes=lists,
                free_before=free,remaining_before_guide_and_allocation=free-total-lists)


if __name__=='__main__':
    if sys.argv[1:]:raise ValueError('local PC inventory only')
    print(json.dumps(review(),indent=2,allow_nan=False))
