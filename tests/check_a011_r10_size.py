"""Rebuild the exact public binding in memory and measure A011-R10 before staging."""
import json
import sys

from check_a011_pair import (PROFILES,OEM,OFFICIAL,read,assemble,AAC,DIR,NEW,PREFIX,
                             R9,R10,folder,digest,checksum,RADIO,RADIO10,BT,BT8,a011_receiver)
from check_a011_readback import record


def plan():
    if not __debug__ or sys.argv[1:]:
        raise ValueError('fixed PC composition only')
    modules,checks=a011_receiver(handoff=True,r7=True,r8=True,r9=True,swipe=True,retry=True)
    assert checks['identity']=='A010 public binding'
    assert not any(checks[k] for k in ('physical','installed','release'))
    assert len(checks['usb_cases'])==26 and checks['controls']==10
    assert set(modules)=={'i30usb.dll','i30aa.exe','i30nav.dll'}
    assert checks['sizes']=={k:len(v) for k,v in modules.items()}
    print(checks['sizes'],file=sys.stderr,flush=True)
    shared={PREFIX+k:v for k,v in modules.items()}
    shared[AAC]=(DIR/'i30lc50.dll').read_bytes()
    assert checksum(shared[AAC])==NEW
    source=read(OEM/'GD13MY',OFFICIAL)
    profiles={}
    for profile in PROFILES:
        ref=record(profile,R9)
        path=folder(profile,R9)/'installed.json'
        assert path.resolve(strict=True)==path and digest(path)==ref['pins'][1]
        before=json.loads(path.read_bytes())
        _,after,row=assemble(profile,source,shared,R10)
        assert after.keys()==before.keys()
        changed={k for k,v in after.items() if before[k]!=v}
        expected={PREFIX+'i30nav.dll',PREFIX+'i30usb.dll'}
        if profile=='enhanced':
            expected.add(RADIO)
            assert after[RADIO]==RADIO10 and after[BT]==BT8
        assert changed==expected
        assert list(row['rollback_pins'])==ref['rollback_pins'] and row['rollback']==ref['rollback']
        assert min(row['stages'][k]['margin'] for k in ('install','before_release','conditional_restore'))>0
        profiles[profile]=dict(owned_clusters=row['owned_clusters'],stages=row['stages'],
                               changed=sorted(changed),archive_bytes=row['bytes'],
                               growth={k:v['peak']-ref['stages'][k]['peak'] for k,v in row['stages'].items()})
    return dict(version=R10,physical=False,installed=False,release=False,staged=False,
                profiles=profiles,sources=checks['composition'],sizes=checks['sizes'],
                modules={k:checksum(v) for k,v in modules.items()})


if __name__=='__main__':
    print(json.dumps(plan(),indent=2,allow_nan=False))
