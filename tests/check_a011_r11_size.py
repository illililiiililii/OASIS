"""Preflight a receiver-only successor with the exact R10 UI, media and restore files."""
import json
import sys

from check_a011_pair import (PROFILES,OEM,OFFICIAL,read,assemble,AAC,DIR,NEW,PREFIX,
                             R10,folder,digest,checksum,a011_receiver,verify_handoff,sizing10)
from check_a011_handoff import reference
from check_a011_readback import record


def plan():
    if not __debug__ or sys.argv[1:]:
        raise ValueError('fixed private PC run')
    base=sizing10()
    modules,checks=a011_receiver(handoff=True,r7=True,r8=True,r9=True,swipe=True,
                                 retry=True,display_retry=True,retry_read=True)
    assert not any(checks[k] for k in ('installed','physical','release'))
    assert checks['identity']=='A010 public binding'
    assert len(checks['usb_cases'])==26 and checks['controls']==10
    assert set(modules)==set(base['modules'])=={'i30nav.dll','i30aa.exe','i30usb.dll'}
    assert {k:len(v) for k,v in modules.items()}==checks['sizes']
    verify_handoff(modules['i30nav.dll'],R10)
    diff={k for k,v in modules.items() if checksum(v)!=base['modules'][k]}
    assert diff=={'i30usb.dll'}
    lab=reference('r10-retry-input')
    assert lab['composition']==checks['composition'] and lab['usb_cases']==checks['usb_cases']
    assert sum(v['normal_playback_pass'] for v in lab['session']['cases'])==19
    shared={PREFIX+k:v for k,v in modules.items()}
    shared[AAC]=(DIR/'i30lc50.dll').read_bytes()
    assert checksum(shared[AAC])==NEW
    source=read(OEM/'GD13MY',OFFICIAL)
    profiles={}
    for profile in PROFILES:
        ref=record(profile,R10)
        path=folder(profile,R10)/'installed.json'
        assert path.resolve(strict=True)==path and digest(path)==ref['pins'][1]
        before=json.loads(path.read_bytes())
        _,after,row=assemble(profile,source,shared,R10)
        assert len(before)==len(after)==125 and after.keys()==before.keys()
        changed={k for k,v in after.items() if before[k]!=v}
        assert changed=={PREFIX+'i30usb.dll'}
        assert list(row['rollback_pins'])==ref['rollback_pins'] and row['rollback']==ref['rollback']
        assert min(row['stages'][k]['margin'] for k in ('install','before_release','conditional_restore'))>0
        profiles[profile]=dict(owned_clusters=row['owned_clusters'],stages=row['stages'],
                               changed=sorted(changed),archive_bytes=row['bytes'],
                               growth={k:v['peak']-ref['stages'][k]['peak'] for k,v in row['stages'].items()})
    return dict(version='A011-R11',physical=False,installed=False,release=False,staged=False,
                profiles=profiles,sources=checks['composition'],sizes=checks['sizes'],
                modules={k:checksum(v) for k,v in modules.items()})


if __name__=='__main__':
    print(json.dumps(plan(),indent=2,allow_nan=False))
