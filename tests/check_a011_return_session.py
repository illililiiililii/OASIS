"""Delayed USB version exchange before four authenticated, isolated ARM sessions."""
import json
import sys
from unittest.mock import patch

from check_a011_route_open import Return,emu,verify,reference,inspect,fixed_peer,AudioPreemption


def exercise(*args):
    frames=tuple(emu.stress_frames(30,12,motion=True))
    baseline=reference('r11-route-open')
    status=Return.status
    close=Return.close_transfer
    bulk=Return.bulk
    # Simulated driver occupancy only. Preserve the receiver's own phase clocks.
    waits=((0,2999),(1500,1499),(2999,0),(1,1))
    observed=[]

    def issue(g,pipe,*params):
        version=not g.version_body_sent
        h=bulk(g,pipe,*params)
        if version:
            if pipe==g.expected_output:
                assert not g.wire_writes[1:] and not getattr(g,'version_pending',None)
                observed.append([])
            assert pipe==(g.expected_input if observed[-1] else g.expected_output)
            assert h and not getattr(g,'version_pending',None)
            g.version_pending=(h,len(observed[-1]))
        return h

    def driver(g,h,*params,func,index):
        result=func(g,h,*params)
        pending=getattr(g,'version_pending',None)
        if pending and pending==(h,index):
            assert not g.authenticated and not g.started_video
            amount=waits[len(observed)-1][index]
            start=g.GetTickCount()
            g.Sleep(amount)
            assert g.GetTickCount()-start==amount
            observed[-1].append(amount)
            g.version_pending=None
        return result

    def partial_driver(func,index):
        def callback(g,h,*params):
            return driver(g,h,*params,func=func,index=index)
        return callback

    with fixed_peer(frames) as motion, patch.object(Return,'bulk',issue), \
         patch.object(Return,'status',partial_driver(status,0)), \
         patch.object(Return,'close_transfer',partial_driver(close,1)):
        current=inspect(*args,enabled=True)
    assert motion==baseline['motion']
    assert observed==[list(x) for x in waits]
    assert current['boundary']==baseline['after']
    assert json.loads(json.dumps(current['paths']))==baseline['unchanged']
    return dict(motion=motion,delays_out_status_in_close_ms=observed,paths=current['paths'],
                openings=current['boundary'],speaker_verified=False)


def run():
    if not __debug__ or sys.argv[1:]:raise ValueError('closed ARM peers only')
    proof=reference('r11-usb-limit')
    for name in ('ce_usb_wait.c','ce_usb_pipe_cancel.c','ce_usb_status_owner.c'):
        AudioPreemption().run_arm(name,'-DOASIS_VERSION_RETURN')
    result=verify(exercise,swipe=True,display_retry=True,retry_read=True,wave_open=True,version_return=True)
    assert not any(result[k] for k in ('physical','installed','release'))
    assert result['identity']=='temporary laboratory' and result['composition']==proof['sources']
    assert len(result['usb_cases'])==proof['usb']==26 and result['controls']==proof['controls']==10
    return dict(physical=False,installed=False,release=False,identity=result['identity'],
                sources=result['composition'],usb=26,controls=10,session=result['session'])


if __name__=='__main__':
    print(json.dumps(run(),indent=2,allow_nan=False))
