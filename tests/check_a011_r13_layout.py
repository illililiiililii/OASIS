"""R13 lab layout, preemption and audio regression. No USB devices."""
from hashlib import sha256
import json
import sys
import pefile
from check_a011_head_layout import verify,emu,reference,checked,fixed_peer,suite,exercise,MARK
from check_a011_wave_boundary import verified_call
from check_a011_pair import R13,sizing13,verify_handoff
from check_a011_readback import record


def layout(raw):
    with pefile.PE(data=raw) as pe:
        image=pe.get_memory_mapped_image()
        assert len(raw)==254976 and pe.FILE_HEADER.Machine==450 and pe.OPTIONAL_HEADER.Subsystem==9
        assert pe.OPTIONAL_HEADER.SizeOfImage==274432 and not pe.get_overlay()
        assert [s.SizeOfRawData for s in pe.sections]==[210432,39936,512,512,512,2048]
        assert pe.sections[0].VirtualAddress==4096 and not pe.OPTIONAL_HEADER.DATA_DIRECTORY[4].Size
        assert image.count(MARK)==1 and image.index(MARK)==0x5134
        clock=image[0x3aac:0x3abc]
        assert clock[:4]==bytes.fromhex('0c008de8') and clock[8:]==bytes.fromhex('4c308fe20c0093e8')
        assert image.count(clock)==1
        call,site=verified_call(pe,image,0x21190)
        assert site==bytes.fromhex('0a00a0e1141081e22e80ffeb003058e20130a013') and image.count(site)==1
        return dict(text=sha256(pe.sections[0].get_data()).hexdigest(),
                    region=sha256(image[0x1000:0x5600]).hexdigest(),
                    clock=clock.hex(),marker=image.index(MARK),wave=call)


def run():
    if not __debug__ or sys.argv[1:]:raise ValueError('closed R13 regression only')
    record('enhanced',R13)
    frames=tuple(emu.stress_frames(30,12,motion=True))
    assert sha256(b''.join(f for f,_ in frames)).hexdigest()==reference('r6-preempt')['guard']['motion']
    def check(dll,*args):
        verify_handoff((dll.parent/'i30nav.dll').read_bytes(),R13)
        sites=layout(dll.read_bytes())
        with fixed_peer(frames):
            routes=suite(dll,*args)
            assert json.loads(json.dumps(routes))==reference('r2-lease')
            display=checked(exercise,dll,*args)
            assert display==reference('r6-preempt')['guard']
        return dict(**sites,route_frames=sum(x['video_ack'] for x in routes['paths']),
                    display_frames=sum(x['acks'] for x in display['cases'].values()),
                    rear_bytes=display['cases']['rear-reject']['bytes_during_rear'])
    r=verify(check,swipe=True,display_retry=True,retry_read=True,wave_open=True,
             version_return=True,version_event=True)
    assert r['identity']=='temporary laboratory' and not any(r[k] for k in ('release','physical','installed'))
    assert len(r['usb_cases'])==26 and r['controls']==10
    plan=sizing13()
    assert r['composition']==plan['sources'] and r['sizes']==plan['sizes']
    return dict(version=R13,physical=False,installed=False,synthetic=True,speaker_verified=False,
                layout=r['session'])


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
