"""Check the isolated early media receiver layout, route release and rear priority."""
import json
import pefile
from hashlib import sha256
from check_a011_music_head import driver,verify,sizing12,emu,reference,checked
from check_a011_route_open import fixed_peer,suite
from check_a011_preempt import exercise
from oasis50_audio import MARK,R12_CLOCK,AudioMonitor


def run():
    frames=tuple(emu.stress_frames(30,12,motion=True))
    def check(dll,*args):
        raw=dll.read_bytes()
        monitor=AudioMonitor(raw,drained_trial=True)
        assert (monitor.lr,monitor.marker)==(0x3a4c,0x50cc)
        try:AudioMonitor(raw)
        except ValueError as exc:assert str(exc)=='unexpected R12 monitor code'
        else:raise AssertionError('normal observer accepted the trial')
        with fixed_peer(frames):
            routes=suite(dll,*args)
            assert json.loads(json.dumps(routes))==reference('r2-lease')
            display=checked(exercise,dll,*args)
            assert display==reference('r6-preempt')['guard']
        with pefile.PE(data=raw) as pe:
            image=pe.get_memory_mapped_image()
            assert pe.FILE_HEADER.Machine==450 and pe.OPTIONAL_HEADER.Subsystem==9
            assert pe.sections[0].VirtualAddress==4096 and not pe.get_overlay()
            assert image.count(MARK)==image.count(R12_CLOCK)==1
            area=sha256(image[0x1000:0x5600]).hexdigest()
            return dict(routes=len(routes['paths']),route_frames=sum(x['video_ack'] for x in routes['paths']),
                        display_frames=sum(x['acks'] for x in display['cases'].values()),
                        rear_bytes=display['cases']['rear-reject']['bytes_during_rear'],
                        clock=image.index(R12_CLOCK)+8,marker=image.index(MARK),region=area,
                        sections=[s.SizeOfRawData for s in pe.sections],image=pe.OPTIONAL_HEADER.SizeOfImage,
                        text=sha256(pe.sections[0].get_data()).hexdigest())
    r=verify(check,swipe=True,display_retry=True,retry_read=True,wave_open=True,version_return=True,media_head=True)
    assert len(r['usb_cases'])==26 and r['controls']==10 and r['identity']=='temporary laboratory'
    unit=r['composition'][driver.UNIT]
    assert unit==driver.DRAINED_PROJECTION
    assert r['composition']==sizing12()['sources']|{driver.UNIT:unit}
    return dict(physical=False,installed=False,source=unit,layout=r['session'])


if __name__=='__main__':
    if not __debug__:raise ValueError('strict checks required')
    print(json.dumps(run(),indent=2))
