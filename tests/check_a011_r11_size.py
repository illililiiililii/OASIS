"""Preflight a receiver-only successor with the exact R10 UI, media and restore files."""
import json
import sys

from check_a011_pair import (PROFILES,OEM,OFFICIAL,read,assemble,AAC,DIR,NEW,PREFIX,
                             R10,R11,folder,digest,checksum,a011_receiver,verify_handoff,sizing10,sizing11)
from check_a011_handoff import reference
from check_a011_readback import record
from check_a011_pair import R12,sizing12,R13,sizing13
from oasis_a011_receiver import CLIENT,GUARDED_VERSION,GUARDED_SWITCH


def require_switch(base,hashes,composition,proof,auth):
    assert all(not any(x[k] for k in ('installed','physical','release')) for x in (proof,auth))
    assert proof['baseline']==base['modules']['i30usb.dll']
    assert hashes==proof['modules']
    assert hashes.keys()==base['modules'].keys()
    assert {k for k in hashes if hashes[k]!=base['modules'][k]}=={'i30usb.dll'}
    assert composition==proof['sources']==auth['sources']==base['sources']|{CLIENT:GUARDED_SWITCH}
    assert auth['session']==reference('r12-version-event-session')['session']
    assert len(proof['before'])==len(proof['after'])==proof['fresh_followups_per_build']==40
    assert len(proof['optional_after'])==10
    seen=set()
    for old,new in zip(proof['before'],proof['after'],strict=True):
        tick,point,delay,signals,sent,accepted=old
        seen.add((tick,point,delay))
        assert sent==(point=='started' or delay==2999) and accepted==(sent and delay!='stop')
        assert signals==([] if point=='identity' and delay=='stop' else ['Switch'])
        expected=['Switch'] if sent or point in ('notify','close') else []
        if not sent and delay!='stop':expected.append('Failure')
        assert new==[tick,point,delay,expected,sent,accepted]
    assert seen=={(t,p,d) for t in (0,0xfffffc00) for p in
                  ('identity','open','notify','close','started') for d in (2999,3000,3001,'stop')}


def plan(*,next_pair=False,event=False,switch=False):
    expected=['--switch-event'] if switch else ['--version-event'] if event else ['--r12'] if next_pair else []
    if not __debug__ or sum((next_pair,event,switch))>1 or sys.argv[1:]!=expected:
        raise ValueError('fixed private PC run')
    previous=R13 if switch else R12 if event else R11 if next_pair else R10
    base=sizing13() if switch else sizing12() if event else sizing11() if next_pair else sizing10()
    modules,checks=a011_receiver(handoff=True,r7=True,r8=True,r9=True,swipe=True,
                                 retry=True,display_retry=True,retry_read=True,
                                 wave_open=next_pair or event or switch,version_return=next_pair or event or switch,
                                 version_event=event or switch,switch_event=switch)
    assert not any(checks[k] for k in ('installed','physical','release'))
    assert checks['identity']=='A010 public binding'
    assert len(checks['usb_cases'])==26 and checks['controls']==10
    assert set(modules)==set(base['modules'])=={'i30nav.dll','i30aa.exe','i30usb.dll'}
    assert {k:len(v) for k,v in modules.items()}==checks['sizes']
    verify_handoff(modules['i30nav.dll'],previous)
    diff={k for k,v in modules.items() if checksum(v)!=base['modules'][k]}
    assert diff=={'i30usb.dll'}
    if switch:
        require_switch(base,{k:checksum(v) for k,v in modules.items()},checks['composition'],
                       reference('r13-switch-event'),reference('r13-switch-auth'))
    elif event:
        proof=reference('r12-version-event')
        assert proof['baseline']==base['modules']['i30usb.dll']
        assert {k:checksum(v) for k,v in modules.items()}==proof['modules']
        assert checks['composition']==proof['sources']==base['sources']|{CLIENT:GUARDED_VERSION}
        assert len(proof['after'])==24 and len(proof['split_after'])==12
        for r in proof['after']+proof['split_after']:
            duration=r[2] if len(r)==5 else r[2]+r[3]
            assert r[-1]=='Ready' and r[-2][-1]==('Ready' if duration==2999 else 'Failure')
    elif next_pair:
        limit=reference('r11-usb-limit')
        session=reference('r11-return-session')
        assert {k:checksum(v) for k,v in modules.items()}==limit['modules']
        assert checks['composition']==limit['sources']==session['sources']
        assert limit['baseline']==base['modules']['i30usb.dll']
        assert len(limit['after'])==12 and all(r[4]=='Ready' and
            r[3]==('Ready' if r[2]<3000 else 'Failure') for r in limit['after'])
        paths=session['session']['paths']
        assert len(paths)==4 and all(r['released'] and r['granted'] and
                                     r['video_ack']==r['video']==12 for r in paths)
    else:
        lab=reference('r10-retry-input')
        assert lab['composition']==checks['composition'] and lab['usb_cases']==checks['usb_cases']
        assert sum(v['normal_playback_pass'] for v in lab['session']['cases'])==19
    shared={PREFIX+k:v for k,v in modules.items()}
    shared[AAC]=(DIR/'i30lc50.dll').read_bytes()
    assert checksum(shared[AAC])==NEW
    source=read(OEM/'GD13MY',OFFICIAL)
    profiles={}
    for profile in PROFILES:
        ref=record(profile,previous)
        path=folder(profile,previous)/'installed.json'
        assert path.resolve(strict=True)==path and digest(path)==ref['pins'][1]
        before=json.loads(path.read_bytes())
        _,after,row=assemble(profile,source,shared,previous)
        assert len(before)==len(after)==125 and after.keys()==before.keys()
        changed={k for k,v in after.items() if before[k]!=v}
        assert changed=={PREFIX+'i30usb.dll'}
        assert list(row['rollback_pins'])==ref['rollback_pins'] and row['rollback']==ref['rollback']
        assert min(row['stages'][k]['margin'] for k in ('install','before_release','conditional_restore'))>0
        if switch:
            assert row['owned_clusters']==ref['owned_clusters']==5724
            assert row['stages']==ref['stages'] and row['restored_inventory']==119
        profiles[profile]=dict(owned_clusters=row['owned_clusters'],stages=row['stages'],
                               changed=sorted(changed),archive_bytes=row['bytes'],
                               growth={k:v['peak']-ref['stages'][k]['peak'] for k,v in row['stages'].items()})
    return dict(version='A011-R13-switch-event' if switch else 'A011-R12-version-event' if event else 'A011-R12' if next_pair else R11,physical=False,installed=False,release=False,staged=False,
                profiles=profiles,sources=checks['composition'],sizes=checks['sizes'],
                modules={k:checksum(v) for k,v in modules.items()})


if __name__=='__main__':
    print(json.dumps(plan(next_pair=sys.argv[1:]==['--r12'],event=sys.argv[1:]==['--version-event'],
                          switch=sys.argv[1:]==['--switch-event']),indent=2,allow_nan=False))
