"""Feed pending terminal notices to a real ARM receiver with a closed, strict TLS peer."""
import json
import sys
from unittest.mock import patch

from check_a011_route_open import Return,emu,verify,reference,inspect,fixed_peer
from test_a011_switch_listener import timeouts,fixture,SwitchListener
from oasis_a011_receiver import CLIENT,DRAINED_ATTACH


def listener(traces):
    # Replay the driver's published batches with the original ARM menu loop.
    # A manual-reset signal can be held until the consumer wakes. It must
    # not be dropped in order to obtain a successful retry.
    cases=[]
    for previous in timeouts('after'):
        assert previous in (['Failure'],['Switch','Failure'])
        statuses=(['CONNECTING'] if len(previous)==2 else [])+['VERSION_FAILED']
        for t in traces:
            assert t['events']==['Switch','Version','Media','Ready']
            cases.append(fixture([previous,t['events'],['Cancel']],
                    statuses+['CONNECTING','AUTHENTICATING','MEDIA','RECONNECT']))
    SwitchListener().replay(cases)
    return len(cases)


def exercise(frames,*args):
    observed=[]
    original=Return.attach
    wait=Return.WaitForSingleObject
    emit=Return.EventModify
    patterns=(('Failure',10),('Failure',2900),('Ready',30),('Failure',2990))

    def attach(g,*a):
        assert not any(i in g.events for i in (41,42))
        g.events.update({41:'Version',42:'Media'})
        prior,delay=patterns[len(observed)]
        g.prior=prior
        g.remaining=delay
        g.cleared=[]
        g.transitions=[]
        result=original(g,*a)
        assert not g.remaining and g.cleared==['Failure','Ready']
        assert g.transitions==['Switch','Version','Media','Ready'],g.transitions
        observed.append(dict(pending=prior,delay=delay,events=g.transitions))
        return result

    def poll(g,h,ms,*a):
        name=g.events.get(h)
        if name in ('Failure','Ready'):
            assert ms==0 and not g.authenticated and not g.pipes and not g.transitions
            if name==g.prior and g.remaining:return 0
            g.cleared.append(name)
            return 258
        if h==3 and ms:
            assert ms==10 and g.remaining>=ms and not g.pipes and not g.transitions
            g.Sleep(ms)
            g.remaining-=ms
            return 258
        return wait(g,h,ms,*a)

    def publish(g,h,op,*a):
        name=g.events.get(h)
        if name in ('Switch','Version','Media','Ready','Failure'):
            assert op==3 and not g.remaining and g.cleared==['Failure','Ready']
            if name=='Media':assert g.authenticated
            g.transitions.append(name)
        return emit(g,h,op,*a)

    with fixed_peer(frames) as motion, patch.object(Return,'attach',attach), \
         patch.object(Return,'WaitForSingleObject',poll),patch.object(Return,'EventModify',publish):
        current=inspect(*args,enabled=True)
    prior=reference('r13-switch-auth')['session']
    assert len(observed)==4 and motion==prior['motion'] and current['boundary']==prior['openings']
    assert json.loads(json.dumps(current['paths']))==prior['paths']
    return dict(motion=motion,sessions=observed,paths=current['paths'],openings=current['boundary'],
                listener_sequences=listener(observed),speaker_verified=False)


def run():
    if not __debug__ or sys.argv[1:]:raise ValueError('fixed offline sessions only')
    # Check x264 output before starting a build. This fixture depends on
    # the available logical cores. Do not substitute another movie.
    frames=tuple(emu.stress_frames(30,12,motion=True))
    with fixed_peer(frames) as motion:
        assert motion==reference('r13-switch-auth')['session']['motion']
    result=verify(lambda *args:exercise(frames,*args),swipe=True,display_retry=True,retry_read=True,wave_open=True,
                  version_return=True,version_event=True,switch_event=True,drain_event=True)
    assert not any(result[k] for k in ('physical','installed','release'))
    assert result['identity']=='temporary laboratory' and len(result['usb_cases'])==26 and result['controls']==10
    assert result['composition']==reference('r13-switch-auth')['sources']|{CLIENT:DRAINED_ATTACH}
    return dict(physical=False,installed=False,release=False,identity=result['identity'],
                sources=result['composition'],usb=26,controls=10,session=result['session'])


if __name__=='__main__':print(json.dumps(run(),indent=2,allow_nan=False))
