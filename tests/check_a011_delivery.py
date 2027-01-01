"""Read-only R7 through R14 inventory review. No removable drive or publication path."""
from hashlib import sha256
import json
from pathlib import PurePosixPath
import shutil
import sys

from check_a011_archive import APP,HOME,ROOT,ROLES,CHECKSUMS,_local,_regular,record,R6,R7,R8,R9,R10,R11,R12,R13,R14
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


INVENTORY8='7d2a20f498f6f3ecb734854839afc025552f60ee7ad9441dc6a8238a2133a3e3'


INVENTORY9='4a1e5e2b41cf44452ff664ce3fce5ad23446fa501055c655162a1b5291f973bf'


INVENTORY10='71c2a1f34743be481484e4cdeabbe7852a51b402a557569e108de54962a5f674'


INVENTORY11='6398bd83bd09bc59e17401f3631e800b7a5f29bfcba9a31d61b7e0df0008e287'


INVENTORY12='11205bb8669ec57ef26707622052693b095cd3b5e51d83283f9dc490c714c0a9'


INVENTORY13='e04934ace2941a26a1e79471f326017e5fbc8f9b658923b73c6e60140ccf5c8f'


INVENTORY14='bf0e67ef712a47b91d2e1802905a0477fb929fa5f0a21c27d742dc70c3282273'


def review(*,r8=False,r9=False,r10=False,r11=False,r12=False,r13=False,r14=False):
    if sum((r8,r9,r10,r11,r12,r13,r14))>1:raise ValueError('select one inventory')
    if not __debug__ or ROOT.parent!=HOME.parent/'astra92':
        raise ValueError('fixed local workspace only')
    version,prior,pin=((R14,R13,INVENTORY14) if r14 else (R13,R12,INVENTORY13) if r13 else (R12,R11,INVENTORY12) if r12 else (R11,R10,INVENTORY11) if r11 else (R10,R9,INVENTORY10) if r10 else (R9,R8,INVENTORY9) if r9 else
                       (R8,R7,INVENTORY8) if r8 else (R7,R6,INVENTORY))
    raw=(DOC/'oasis91'/(version.lower()+'-inventory.json')).read_bytes().replace(b'\r\n',b'\n')
    assert sha256(raw).hexdigest()==pin
    plan=json.loads(raw)
    assert plan['version']==version and plan['inventory_only'] and not plan['physical'] and not plan['release']
    total=lists=0
    result={}
    for restore in (False,True):
        for i,edition in enumerate(('enhanced','base')):
            role=ROLES[2]+'/'+edition if restore else ROLES[i]
            previous=inputs(role,edition,prior,restore)[0]
            current,pin,count,length=inputs(role,edition,version,restore)
            assert plan['roles'][role]==dict(files=44,bytes=count,list_sha256=pin)
            result[role]=changes(previous,current,restore)
            total+=count
            lists+=length
    assert total==plan['independent_bytes'] and result.keys()==plan['roles'].keys()
    other=kits('verify')
    assert not other['physical']
    free=shutil.disk_usage(ROOT.parent).free
    return dict(physical=False,release=False,version=version,prior=prior,changed=result,
                existing_pc_kits=other,independent_payload_bytes=total,list_bytes=lists,
                free_before=free,remaining_before_guide_and_allocation=free-total-lists)


if __name__=='__main__':
    if sys.argv[1:] not in ([],['--r8'],['--r9'],['--r10'],['--r11'],['--r12'],['--r13'],['--r14']):raise ValueError('local PC inventory only')
    print(json.dumps(review(r8=sys.argv[1:]==['--r8'],r9=sys.argv[1:]==['--r9'],r10=sys.argv[1:]==['--r10'],r11=sys.argv[1:]==['--r11'],r12=sys.argv[1:]==['--r12'],r13=sys.argv[1:]==['--r13'],r14=sys.argv[1:]==['--r14']),indent=2,allow_nan=False))
