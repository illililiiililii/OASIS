"""Only the matching, fully restored R4 through R9 virtual disk may enter the second cycle."""
import json

from check87_cycle import SEED,lab
from check98_repeat import ORDER
from check_a011_readback import record,R4,R5,R6,R7,R8,R9,PROFILES
from check_a011_pair import HOME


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
    if (not __debug__ or profile not in PROFILES or version not in (R4,R5,R6,R7,R8,R9) or
            dest!=HOME/f'{version}-{profile}-cycle2' or dest.resolve(strict=True)!=dest):
        raise ValueError('only R4 through R9 PC repeat paths')
    original=HOME/f'{version}-{profile}-cycle1'
    row,digest=read_receipt(original,ORDER[-1],profile,version)
    js=[SEED]+[(original/k/'writes.bin',row[k]['pin']) for k in ORDER]
    return js,evidence(row,digest,js)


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
