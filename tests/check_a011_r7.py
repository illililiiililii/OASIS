"""Exercise the R7 through R9 laboratory counterpart before starting the installed CE tests."""
import json
import sys
from unittest.mock import patch
from check_a011_source import installed_r7,installed_r8,installed_r9
from check_a011_handoff import reference
from check_a011_lease import suite
from check_a011_preempt import exercise
from check205_arm import checked
from check188_worker import emu


def review(*,r8=False,r9=False):
    if r8 and r9:raise ValueError("select one revision")
    if not __debug__:raise ValueError('enabled checks required')
    observed={}
    timed=emu.NativeUsbStress.SendMessageTimeout
    def scalar(g,window,code,request,detail,*args):
        if detail:
            assert (window,code,request,detail)==(0x9000,0x8002,0,0x4f415032)
        return timed(g,window,code,request,0,*args)
    def probe(*args):
        with patch.object(emu.NativeUsbStress,'SendMessageTimeout',scalar):
            routes=suite(*args)
            assert json.loads(json.dumps(routes))==reference('r2-lease')
            display=checked(exercise,*args)
            assert display==reference('r6-preempt')['guard']
        observed.update(paths=len(routes['paths']),
                        samples=sum(len(x['status_bits']) for x in routes['paths']),
                        route_frames=sum(x['video_ack'] for x in routes['paths']),
                        display_frames=sum(x['acks'] for x in display['cases'].values()),
                        bytes_during_rear=display['cases']['rear-reject']['bytes_during_rear'])
    selected=installed_r9 if r9 else installed_r8 if r8 else installed_r7
    with selected('Route205Packet',exercise=probe) as (_,files,raw):
        assert len(raw)==(253440 if r8 or r9 else 252928) and observed['samples']==52
    assert not files
    return dict(**observed,physical=False,installed=False,speaker_verified=False,
                window='legacy scalar',checks=['USB 26','preferences 10','display match','route readback'])


if __name__=='__main__':
    if sys.argv[1:] not in ([],['--r8'],['--r9']):raise ValueError('no hardware arguments')
    print(json.dumps(review(r8=sys.argv[1:]==['--r8'],r9=sys.argv[1:]==['--r9']),indent=2))
