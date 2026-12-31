"""Verify a full-mix build in the closed AA receiver and confirm stock preemption."""
import json
import sys
from hashlib import sha256
import pefile
from check_a011_head_layout import driver,verify,sizing12,emu,reference,checked,fixed_peer,suite,exercise,MARK,R12_CLOCK,AudioMonitor
from check89_clockarm import compare_site


def run():
    frames=tuple(emu.stress_frames(30,12,motion=True))
    assert sha256(b''.join(f for f,_ in frames)).hexdigest()==reference('r6-preempt')['guard']['motion']
    def check(dll,*args):
        raw=dll.read_bytes()
        with pefile.PE(data=raw) as pe:
            image=pe.get_memory_mapped_image()
            assert pe.FILE_HEADER.Machine==450 and pe.OPTIONAL_HEADER.Subsystem==9
            assert pe.sections[0].VirtualAddress==4096 and not pe.get_overlay()
            assert image.count(MARK)==image.count(R12_CLOCK)==1
            pos=compare_site(pe,worker194=True,r12=True)[0]
            assert pos==0x554c
            layout=dict(clock=image.index(R12_CLOCK)+8,marker=image.index(MARK),utc=pos,
                        region=sha256(image[0x1000:0x5600]).hexdigest(),
                        sections=[s.SizeOfRawData for s in pe.sections],image=pe.OPTIONAL_HEADER.SizeOfImage,
                        text=sha256(pe.sections[0].get_data()).hexdigest())
        print('layout',layout,file=sys.stderr,flush=True)
        monitor=AudioMonitor(raw,full_mix_trial=True)
        for kwargs,error in (({},'unexpected R12 monitor code'),
                             ({'drained_trial':True},'unexpected drained trial'),
                             ({'drained_trial':True,'full_mix_trial':True},'conflicting monitor trials')):
            try:AudioMonitor(raw,**kwargs)
            except ValueError as exc:assert str(exc)==error
            else:raise AssertionError('wrong observer accepted the trial')
        assert (monitor.lr,monitor.marker)==(0x3a4c,0x50cc)
        with fixed_peer(frames):
            routes=suite(dll,*args)
            assert json.loads(json.dumps(routes))==reference('r2-lease')
            display=checked(exercise,dll,*args)
            assert display==reference('r6-preempt')['guard']
        from check_a011_mix_signal import paths
        signal=paths(frames,dll,*args)
        return dict(**layout,synthetic=True,speaker_verified=False,paths=signal,routes=len(routes['paths']),route_frames=sum(x['video_ack'] for x in routes['paths']),
                    display_frames=sum(x['acks'] for x in display['cases'].values()),
                    rear_bytes=display['cases']['rear-reject']['bytes_during_rear'])
    r=verify(check,swipe=True,display_retry=True,retry_read=True,wave_open=True,version_return=True,full_mix=True)
    assert len(r['usb_cases'])==26 and r['controls']==10 and r['identity']=='temporary laboratory'
    assert r['composition']==sizing12()['sources']|{driver.QUEUE:driver.MIX_COMPOSED}
    assert not any(r[k] for k in ('installed','physical','release'))
    return dict(physical=False,installed=False,release=False,source=driver.MIX_COMPOSED,layout=r['session'])


if __name__=='__main__':
    if not __debug__ or sys.argv[1:]:raise ValueError('strict checks required')
    print(json.dumps(run(),indent=2))
