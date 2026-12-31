"""Exercise the R7 through R12 laboratory counterpart before starting the installed CE tests."""
from hashlib import sha256
import json
import sys
from unittest.mock import patch
from check_a011_source import installed_r7,installed_r8,installed_r9,installed_r10,installed_r11,installed_r12
from check_a011_handoff import reference
from check_a011_lease import suite
from check_a011_preempt import exercise
from check205_arm import checked
from check188_worker import emu


def review(*,r8=False,r9=False,r10=False,r11=False,r12=False):
    if sum((r8,r9,r10,r11,r12))>1:raise ValueError("select one revision")
    if not __debug__:raise ValueError('enabled checks required')
    # The encoder's thread count can vary with host CPU affinity. Never
    # compare a changed bitstream to the stored decoded pictures.
    control=reference('r6-preempt')['guard']
    frames=tuple(emu.stress_frames(30,12,motion=True))
    if sha256(b''.join(f for f,_ in frames)).hexdigest()!=control['motion']:
        raise ValueError('motion input differs from R6 before ARM execution')
    def frozen(fps,n,motion):
        assert (fps,n,motion)==(30,12,True)
        return list(frames)
    observed={}
    timed=emu.NativeUsbStress.SendMessageTimeout
    def scalar(g,window,code,request,detail,*args):
        if detail:
            assert (window,code,request,detail)==(0x9000,0x8002,0,0x4f415033 if r10 or r11 or r12 else 0x4f415032)
        return timed(g,window,code,request,0,*args)
    def probe(*args):
        with patch.object(emu.NativeUsbStress,'SendMessageTimeout',scalar):
            routes=suite(*args)
            assert json.loads(json.dumps(routes))==reference('r2-lease')
            with patch.object(emu,'stress_frames',frozen):
                display=checked(exercise,*args)
            assert display==control
        observed.update(paths=len(routes['paths']),
                        samples=sum(len(x['status_bits']) for x in routes['paths']),
                        route_frames=sum(x['video_ack'] for x in routes['paths']),
                        display_frames=sum(x['acks'] for x in display['cases'].values()),
                        bytes_during_rear=display['cases']['rear-reject']['bytes_during_rear'])
    selected=installed_r12 if r12 else installed_r11 if r11 else installed_r10 if r10 else installed_r9 if r9 else installed_r8 if r8 else installed_r7
    with selected('Route205Packet',exercise=probe) as (_,files,raw):
        assert len(raw)==(254464 if r10 or r11 or r12 else 253440 if r8 or r9 else 252928) and observed['samples']==52
    assert not files
    return dict(**observed,physical=False,installed=False,speaker_verified=False,
                window='legacy scalar',checks=['USB 26','preferences 10','display match','route readback'])


if __name__=='__main__':
    if sys.argv[1:] not in ([],['--r8'],['--r9'],['--r10'],['--r11'],['--r12']):raise ValueError('no hardware arguments')
    print(json.dumps(review(r8=sys.argv[1:]==['--r8'],r9=sys.argv[1:]==['--r9'],r10=sys.argv[1:]==['--r10'],r11=sys.argv[1:]==['--r11'],
                            r12=sys.argv[1:]==['--r12']),indent=2))
