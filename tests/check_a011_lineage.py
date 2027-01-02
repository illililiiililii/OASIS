"""Only the matching, fully restored virtual disk may enter the second cycle."""
import json

from check87_cycle import SEED,lab
from check98_repeat import ORDER
from check_a011_readback import record,R4,R5,R6,R7,R8,R9,PROFILES
from check_a011_pair import HOME,R13,R14

R14_RETURN='4928fb1e353034bb8753e23680fb5437465ef012cc66a9dfe39db2ee6caf594d'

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
    if (version,profile)==('A011-R17','enhanced'):
        from check_oasis95_stage import receipt
        info=receipt()
    elif (version,profile)==('A011-R15','enhanced'):
        from check_oasis93_stage import receipt
        info=receipt()
    else:
        info=record(profile,version)
    assert row['version']==version and row['profile']==profile and row['physical'] is False
    assert row['pins']==info['pins'] and row['rollback_pins']==info['rollback_pins']
    assert row['seed']['pin']==SEED[1]
    assert [k for k in ORDER if k in row]==list(ORDER[:ORDER.index(step)+1])
    return row,digest


def prefix(dest,profile,version):
    side=version in ('A011-R15','A011-R17') and profile=='enhanced'
    if (not __debug__ or profile not in PROFILES or (not side and version not in lab.A011_REPEAT) or
            dest!=HOME/f'{version}-{profile}-cycle2' or dest.resolve(strict=True)!=dest):
        raise ValueError('only recognized A011 PC repeat paths')
    original=HOME/f'{version}-{profile}-cycle1'
    row,digest=read_receipt(original,ORDER[-1],profile,version)
    if version=='A011-R17' and side:
        from check_oasis95_return import verified_first
        verified_first(row,digest)
    elif side:
        from check_oasis93_completion import COLD
        if digest!=COLD or row['restore-cold']['raw']!=row['restore-applied']['raw']:
            raise ValueError('wrong first R15 return')
    js=[SEED]+[(original/k/'writes.bin',row[k]['pin']) for k in ORDER]
    return js,evidence(row,digest,js)


def audit_start(profile,version,cycle):
    """Read-only audits must use the same starting APP and media as the CE runner."""
    if not __debug__ or cycle not in ('cycle1','cycle2'):
        raise ValueError('unknown menu audit')
    dest=HOME/f'{version}-{profile}-{cycle}'
    if cycle=='cycle1':
        return dest,[SEED],None,None
    if version not in (R13,R14) or profile!='enhanced':
        raise ValueError('unreviewed return')
    required=R14_RETURN if version==R14 else R13_RETURN
    js,proof=prefix(dest,profile,version)
    if proof['receipt']!=required:
        raise ValueError('unrecognized first return')
    first,digest=read_receipt(HOME/f'{version}-{profile}-cycle1',ORDER[-1],profile,version)
    cold=first['restore-cold']
    if (digest!=required or cold['raw']!=first['restore-applied']['raw'] or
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


SECOND_RETURN='c50c443bc1d251ac6d758ed50183657be140da819617bd4d7340b6e16d98b3a7'
SECOND_COLD='cb87ab439ddb6be14dc1c8af80ff8f32d17ffd7cd0de9060a0ebd797b0ac3d04'
SECOND_JOURNAL='c1dc6b8417a5053cc3838bb30b7abc4c091b112cfac2f1b567b3f4db8d223c0a'
SECOND_REPORT='e41f11d04fa427f36083ae1082cc0747a9378840f5a7170643da949a79bd9d1d'


def require_cold(dest,current):
    """Never continue from the earlier desktop that showed the menu mid GPS log update."""
    cold,pin=read_receipt(dest,'install-cold','enhanced',R13)
    if (pin!=SECOND_COLD or cold['install-cold']['pin']!=SECOND_JOURNAL or
            cold!={k:v for k,v in current.items() if k not in ORDER[3:]}):
        raise ValueError('wrong second R13 menu snapshot')
    path=dest/'install-cold'/'report.json'
    with lab.read_share(path):
        if path.resolve(strict=True)!=path or lab.file_hash(path)!=SECOND_REPORT:
            raise ValueError('changed second R13 menu evidence')


def check_inputs(dest,profile,version,step,journals):
    """Called with the journal files held and hashed before launching the observer."""
    expected,proof=prefix(dest,profile,version)
    if version==R14 and profile=='enhanced' and proof['receipt']!=R14_RETURN:
        raise ValueError('wrong R14 first return')
    i=ORDER.index(step)
    if i:
        current,_=read_receipt(dest,ORDER[i-1],profile,version)
        assert current['first_return']==proof
        if (version,profile)==(R13,'enhanced') and step.startswith('restore-'):
            require_cold(dest,current)
            if step in ('restore-applied','restore-cold'):
                from check_a011_tail_plan import require_preparation
                require_preparation(dest,current)
        expected.extend((dest/k/'writes.bin',current[k]['pin']) for k in ORDER[:i])
    if expected!=journals or any(p.resolve(strict=True)!=p for p,_ in expected):
        raise ValueError('missing, redirected, reordered or foreign journals')
