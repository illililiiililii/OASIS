"""Only the matching, fully restored virtual disk may enter the second cycle."""
import json

from check87_cycle import SEED,lab
from check98_repeat import ORDER
from check_a011_readback import record,R4,R5,R6,R7,R8,R9,PROFILES
from check_a011_pair import HOME,R13

R13_RETURN='498b4dd6a6de63d70b767de8953733323e9163aa497a06fed470c5612a4545bb'


def evidence(first,digest,js):
    cold=first['restore-cold']
    if (not __debug__ or first['physical'] is not False or 'first_return' in first or
            cold['app_count']!=119 or cold['settings_count']!=18 or
            cold['marker'] is not None or cold['cold_menu'] is not True or cold['overlay_sectors'][0] or
            cold['media']!=first['restore-applied']['media'] or
            [h for _,h in js]!=[SEED[1]]+[first[k]['pin'] for k in ORDER]):
        raise ValueError('require exact virtual cold return')
    return dict(receipt=digest,pins=[h for _,h in js],media=cold['media'])


def read_receipt(directory,step,profile,version):
    path=directory/(step+'.json')
    assert path.resolve(strict=True)==path
    with lab.read_share(path):
        row=json.loads(path.read_bytes())
        digest=lab.file_hash(path)
    info=record(profile,version)
    assert row['version']==version and row['profile']==profile and row['physical'] is False
    assert row['pins']==info['pins'] and row['rollback_pins']==info['rollback_pins']
    assert row['seed']['pin']==SEED[1]
    assert [k for k in ORDER if k in row]==list(ORDER[:ORDER.index(step)+1])
    return row,digest


def prefix(dest,profile,version):
    if (not __debug__ or profile not in PROFILES or version not in lab.A011_REPEAT or
            dest!=HOME/f'{version}-{profile}-cycle2' or dest.resolve(strict=True)!=dest):
        raise ValueError('only recognized A011 PC repeat paths')
    original=HOME/f'{version}-{profile}-cycle1'
    row,digest=read_receipt(original,ORDER[-1],profile,version)
    js=[SEED]+[(original/k/'writes.bin',row[k]['pin']) for k in ORDER]
    return js,evidence(row,digest,js)


def audit_start(profile,version,cycle):
    """Read-only audits must use the same starting APP and media as the CE runner."""
    if not __debug__ or cycle not in ('cycle1','cycle2'):
        raise ValueError('unknown menu audit')
    dest=HOME/f'{version}-{profile}-{cycle}'
    if cycle=='cycle1':
        return dest,[SEED],None,None
    if (version,profile)!=(R13,'enhanced'):
        raise ValueError('unreviewed return')
    js,proof=prefix(dest,profile,version)
    if proof['receipt']!=R13_RETURN:
        raise ValueError('unrecognized first return')
    first,digest=read_receipt(HOME/f'{version}-{profile}-cycle1',ORDER[-1],profile,version)
    cold=first['restore-cold']
    if (digest!=R13_RETURN or cold['raw']!=first['restore-applied']['raw'] or
            cold['raw']['differing'] or cold['raw']['members']!=119 or
            cold['raw']['owned']!=322419 or cold['overlay_sectors'][1]):
        raise ValueError('wrong restored APP')
    for path,pin in js:
        if path.resolve(strict=True)!=path:
            raise ValueError('redirected input')
        with lab.read_share(path):
            if lab.file_hash(path)!=pin:
                raise ValueError('wrong initial journal')
    return dest,js,proof,cold['raw']


def verify_origin(row,proof):
    if (('first_return' in row)!=(proof is not None) or row.get('first_return')!=proof):
        raise ValueError('wrong cycle origin')


def check_install_pin(cycle,digest,first,repeat=None):
    if cycle=='cycle1' and repeat is None and digest==first:
        return
    if (cycle=='cycle2' and repeat==digest and digest!=first and isinstance(digest,str)
            and len(digest)==64 and all(c in '0123456789abcdef' for c in digest)):
        return
    raise ValueError('wrong installation receipt')


def check_inputs(dest,profile,version,step,journals):
    """Called with the journal files held and hashed before launching the observer."""
    expected,proof=prefix(dest,profile,version)
    i=ORDER.index(step)
    if i:
        current,_=read_receipt(dest,ORDER[i-1],profile,version)
        assert current['first_return']==proof
        expected.extend((dest/k/'writes.bin',current[k]['pin']) for k in ORDER[:i])
    if expected!=journals or any(p.resolve(strict=True)!=p for p,_ in expected):
        raise ValueError('missing, redirected, reordered or foreign journals')
