"""Check the ownership window through strict ARM peer playback and normal closure."""
import sys
import json
from unittest.mock import patch
from check_a011_owned_attach import Composite,kit
from check_a011_drain_session import exercise,Return,emu,verify,reference,fixed_peer


def overlap(frames,dll,*args):
    active={'refs':0}
    attempts=[]
    schedules=[0,4,8,11]
    create=Return.CreateEventW
    close=Return.CloseHandle
    send=Return.send_video
    closed=[]

    def acquire(g,attrs,manual,initial,name,*a):
        if not name or g.text(name)!=Composite.owner_name:
            return create(g,attrs,manual,initial,name,*a)
        assert not attrs and manual==1 and not initial and active['refs']==0
        g.event_error=0
        active['refs']=1
        return Composite.owner_token

    def release(g,h,*a):
        if h!=Composite.owner_token:return close(g,h,*a)
        assert active['refs']==1 and g.transitions==['Switch','Version','Media','Ready']
        assert not g.wave_opened and not g.wave_slots and not g.pipes
        active['refs']=0
        closed.append(True)
        return 1

    def rival(g,index):
        assert active['refs']==1 and g.authenticated
        if index==schedules[len(closed)]:
            other=Composite(dll,active)
            result=other.attach()
            assert not any(result[k] for k in ('accepted','signals','controls','opened','inputs'))
            assert not other.polls and other.ms==other.start and active['refs']==1
            attempts.append(index)
        return send(g,index)

    with patch.object(Return,'CreateEventW',acquire),patch.object(Return,'CloseHandle',release), \
            patch.object(Return,'send_video',rival):
        session=exercise(frames,dll,*args)
    assert attempts==schedules and len(closed)==4 and active['refs']==0
    assert json.loads(json.dumps(session))==reference('r13-drain-session')['session']
    return dict(shared_owner_rejected=attempts,handles_after=active['refs'],prior=session)


def run():
    if not __debug__ or sys.argv[1:]:raise ValueError('offline owner only')
    frames=tuple(emu.stress_frames(30,12,motion=True))
    with fixed_peer(frames) as motion:assert motion==reference('r13-switch-auth')['session']['motion']
    result=verify(lambda *args:overlap(frames,*args),swipe=True,display_retry=True,retry_read=True,
                  wave_open=True,version_return=True,version_event=True,switch_event=True,
                  drain_event=True,owned=True)
    assert not any(result[k] for k in ('physical','installed','release'))
    assert result['identity']=='temporary laboratory' and len(result['usb_cases'])==26 and result['controls']==10
    assert result['composition']==reference('r13-drain-session')['sources']|{kit.CLIENT:kit.OWNED_ATTACH}
    return dict(physical=False,installed=False,release=False,identity=result['identity'],
                sources=result['composition'],usb=26,controls=10,session=result['session'])


if __name__=='__main__':print(json.dumps(run(),indent=2,allow_nan=False))
