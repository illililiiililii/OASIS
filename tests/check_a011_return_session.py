"""Delayed USB version exchange before four authenticated, isolated ARM sessions."""
import json
import sys
from unittest.mock import patch

from check_a011_route_open import Return,emu,verify,reference,inspect,fixed_peer,AudioPreemption


def exercise(*args,event=False):
    frames=tuple(emu.stress_frames(30,12,motion=True))
    baseline=reference('r11-route-open')
    status=Return.status
    close=Return.close_transfer
    bulk=Return.bulk
    # Simulated driver occupancy only. Preserve the receiver's own phase clocks.
    waits=((0,2999),(1500,1499),(2999,0),(1,1))
    observed=[]
    listener=[]
    if event:
        waits=((0,0),(1500,0),(0,2999),(1,1))
        pending_ms=(2999,1499,0,1)
    create=Return.CreateEventW

    def notice(g,attrs,manual,initial,name,*extra):
        handle=create(g,attrs,manual,initial,name,*extra)
        if event and name and g.text(name).split('.')[-1]=='Version':
            assert not g.authenticated and not g.started_video
            assert len(listener)+1==len(observed) and len(observed[-1])==2
            delay=pending_ms[len(listener)]
            before=g.GetTickCount()
            g.Sleep(delay)
            assert g.GetTickCount()-before==delay
            listener.append(delay)
        return handle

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
         patch.object(Return,'close_transfer',partial_driver(close,1)), \
         patch.object(Return,'CreateEventW',notice):
        current=inspect(*args,enabled=True)
    assert motion==baseline['motion']
    assert observed==[list(x) for x in waits]
    assert current['boundary']==baseline['after']
    assert json.loads(json.dumps(current['paths']))==baseline['unchanged']
    report=dict(motion=motion,delays_out_status_in_close_ms=observed,paths=current['paths'],
                openings=current['boundary'],speaker_verified=False)
    if event:
        assert tuple(listener)==pending_ms
        report['event_open_ms']=listener
    return report


def run():
    if not __debug__ or sys.argv[1:] not in ([],['--version-event'],['--switch-event']):raise ValueError('closed ARM peers only')
    event=bool(sys.argv[1:])
    switch=sys.argv[1:]==['--switch-event']
    proof=reference('r13-switch-event' if switch else 'r12-version-event' if event else 'r11-usb-limit')
    if event:
        from check_a011_pair import sizing12
        from oasis_a011_receiver import CLIENT,GUARDED_VERSION,GUARDED_SWITCH
        assert proof['sources']==sizing12()['sources']|{CLIENT:GUARDED_SWITCH if switch else GUARDED_VERSION}
    for name in ('ce_usb_wait.c','ce_usb_pipe_cancel.c','ce_usb_status_owner.c'):
        AudioPreemption().run_arm(name,'-DOASIS_VERSION_RETURN')
    result=verify(lambda *args: exercise(*args,event=event),swipe=True,display_retry=True,
                  retry_read=True,wave_open=True,version_return=True,version_event=event,switch_event=switch)
    assert not any(result[k] for k in ('physical','installed','release'))
    assert result['identity']=='temporary laboratory' and result['composition']==proof['sources']
    assert len(result['usb_cases'])==proof['usb']==26 and result['controls']==proof['controls']==10
    if switch:
        assert json.loads(json.dumps(result['session']))==reference('r12-version-event-session')['session']
    return dict(physical=False,installed=False,release=False,identity=result['identity'],
                sources=result['composition'],usb=26,controls=10,session=result['session'])


if __name__=='__main__':
    print(json.dumps(run(),indent=2,allow_nan=False))
