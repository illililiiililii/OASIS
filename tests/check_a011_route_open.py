"""Measure split output visibility inside open and prepare, using isolated ARM peers."""
from contextlib import contextmanager
from hashlib import sha256
import json
import sys
from unittest.mock import patch

from check188_worker import emu
from check_a011_guide_retry import verify
from check_a011_lease import FLAGS,AudioPreemption,Return,suite
from check_a011_handoff import reference
from check_a011_pair import a011_receiver,checksum,verify_handoff,R11
from oasis_a011_receiver import UNIT,ACQUIRE,ACQUIRE_PIN


def inspect(*args,enabled):
    opener=Return.waveOutOpen
    boundary=[]

    def sample(g):
        assert all(0<=h-0x6200<len(g.names) for h in g.signals189)
        return sum(FLAGS[g.names[h-0x6200]] for h,v in g.signals189.items() if v)

    def opened(g,handle,device,fmt,callback,instance,flags,*extra):
        before=sample(g)
        rc=opener(g,handle,device,fmt,callback,instance,flags,*extra)
        if not flags:
            assert not g.wave_slots and g.wave_opened==int(not rc)
            assert sample(g)==before and before&~2==(129 if enabled else 137)
            boundary.append(dict(bits=before,refused=bool(rc),prepared=0))
        return rc

    def prepared(g,*params):
        edge=boundary[-1]
        assert sample(g)==edge['bits'] and not edge['refused']
        rc=super(Return,g).waveOutPrepareHeader(*params)
        assert rc==0 and sample(g)==edge['bits']
        edge['prepared']+=1
        return rc

    with patch.object(Return,'waveOutOpen',opened),patch.object(Return,'waveOutPrepareHeader',prepared):
        rows=suite(*args)
    assert [b['prepared'] for b in boundary]==[16,16,16,16,0,16,16]
    samples=[b['bits'] for b in boundary]
    AudioPreemption().run_arm('ce_a011_lease.c','-DA011_OPENING',
                              '-DA011_SAMPLES='+','.join(map(str,samples)))
    return dict(rows,boundary=boundary)


@contextmanager
def fixed_peer(frames):
    motion=sha256(b''.join(f for f,_ in frames)).hexdigest()
    assert motion==reference('r6-preempt')['guard']['motion']
    def frozen(fps,n,motion):
        assert (fps,n,motion)==(30,12,True)
        return list(frames)
    # Same legacy scalar response as the R11 route regression. Require the
    # actual wide request before forwarding to the original timeout checks.
    timed=emu.NativeUsbStress.SendMessageTimeout
    def scalar(g,window,code,request,detail,*args):
        if detail:
            assert (window,code,request,detail)==(0x9000,0x8002,0,0x4f415033)
        return timed(g,window,code,request,0,*args)
    with patch.object(emu.NativeUsbStress,'SendMessageTimeout',scalar),patch.object(emu,'stress_frames',frozen):
        yield motion


def compare():
    options=dict(swipe=True,display_retry=True,retry_read=True)
    baseline=reference('r11-sizing')
    frames=tuple(emu.stress_frames(30,12,motion=True))
    motion=reference('r6-preempt')['guard']['motion']
    runs=[]
    for enabled in (False,True):
        def exercise(*args):
            with fixed_peer(frames) as pin:
                assert pin==motion
                return inspect(*args,enabled=enabled)
        run=verify(exercise,wave_open=enabled,**options)
        assert not any(run[k] for k in ('physical','installed','release'))
        assert len(run['usb_cases'])==26 and run['controls']==10
        runs.append(run)
        print('observed opens',enabled,len(run['session']['boundary']),file=sys.stderr,flush=True)
    old,new=runs
    assert old['composition']==baseline['sources']
    assert new['composition']==old['composition']|{UNIT:new['composition'][UNIT],ACQUIRE:ACQUIRE_PIN}
    assert new['composition'][UNIT]!=old['composition'][UNIT]
    assert json.loads(json.dumps(old['session']['paths']))==reference('r2-lease')['paths']
    assert old['session']['paths']==new['session']['paths']
    assert old['session']['bits']==new['session']['bits']==FLAGS
    for a,b in zip(old['session']['boundary'],new['session']['boundary'],strict=True):
        assert a==b|{'bits':b['bits']|8}
    modules,checks=a011_receiver(handoff=True,r7=True,r8=True,r9=True,retry=True,wave_open=True,**options)
    assert checks['identity']=='A010 public binding'
    assert not any(checks[k] for k in ('physical','release','installed'))
    assert checks['composition']==new['composition']
    assert checks['usb_cases']==old['usb_cases']==new['usb_cases'] and checks['controls']==10
    verify_handoff(modules['i30nav.dll'],R11)
    hashes={k:checksum(v) for k,v in modules.items()}
    assert hashes.keys()==baseline['modules'].keys()
    assert {k for k,v in hashes.items() if v!=baseline['modules'][k]}=={'i30usb.dll'}
    assert checks['sizes']=={k:len(v) for k,v in modules.items()}
    return dict(physical=False,installed=False,release=False,staged=False,speaker_verified=False,
                sizes=checks['sizes'],modules=hashes,sources=checks['composition'],
                controls=checks['controls'],usb=len(checks['usb_cases']),bits=FLAGS,
                window='legacy scalar',motion=motion,
                before=old['session']['boundary'],after=new['session']['boundary'],
                unchanged=old['session']['paths'])


if __name__=='__main__':
    if not __debug__ or sys.argv[1:]:raise ValueError('closed PC peers only')
    print(json.dumps(compare(),indent=2,allow_nan=False))
