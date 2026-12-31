"""Read-only A011-R7 package sizing. The two updated modules must travel together."""
from hashlib import sha256
import json
import sys

from check_a011_pair import (PROFILES,PREFIX,OEM,OFFICIAL,read,assemble,NEW,AAC,
                             a011_receiver,R6,folder,digest)
from check_a011_readback import record

UPDATES={PREFIX+'i30usb.dll',PREFIX+'i30nav.dll'}


def profile7():
    modules,checks=a011_receiver(handoff=True,r7=True)
    assert not any(checks[k] for k in ('release','physical','installed'))
    assert len(checks['usb_cases'])==26 and checks['controls']==10
    assert checks['identity']=='A010 public binding'
    assert set(modules)=={'i30usb.dll','i30aa.exe','i30nav.dll'}
    for k,v in modules.items():
        assert checks['sizes'][k]==len(v)
    print('bound',checks['sizes'],file=sys.stderr,flush=True)
    return modules,checks


if __name__=='__main__':
    if not __debug__ or sys.argv[1:]:raise ValueError('offline composition only')
    from check_a011_pair import DIR
    modules,checks=profile7()
    shared={PREFIX+k:v for k,v in modules.items()}
    shared[AAC]=(DIR/'i30lc50.dll').read_bytes()
    assert sha256(shared[AAC]).hexdigest()==NEW
    original=read(OEM/'GD13MY',OFFICIAL)
    metrics={}
    for profile in PROFILES:
        ref=record(profile,R6)
        path=folder(profile,R6)/'installed.json'
        assert path.resolve(strict=True)==path and digest(path)==ref['pins'][1]
        before=json.loads(path.read_bytes())
        _,after,row=assemble(profile,original,shared)
        assert before.keys()==after.keys()
        assert {k for k in before if before[k]!=after[k]}==UPDATES
        assert list(row['rollback_pins'])==ref['rollback_pins'] and row['rollback']==ref['rollback']
        assert row['stages']['conditional_restore']==ref['stages']['conditional_restore']
        metrics[profile]={k:row[k] for k in ('owned_clusters','stages','bytes')}
    print(json.dumps(dict(physical=False,installed=False,release=False,profiles=metrics,
                          sources=checks['composition'],sizes=checks['sizes'],
                          modules={k:sha256(v).hexdigest() for k,v in modules.items()}),
                     indent=2,allow_nan=False))
