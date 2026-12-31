"""Turn on rear ownership during a rearmed USB guidance yield, after a picture."""
from hashlib import sha256
import json
import sys
from unittest.mock import patch

from check_a011_guide_rearm import driver,rearm,verify,verify_handoff,R10,reference
from check_a011_retry_rear import Interrupted,Moves,BASE,emu,checked


class YieldRear(Interrupted):
    def setup(self,after):
        Moves.setup(self,after,10)
        self.where=None
        self.transition=[]
        self.painted=[]
        self.yields=[]
        self.refusals=12  # Disable the older probe-count injection.
        self.cut=0

    def SendMessageTimeout(self,w,code,request,detail,flags,timeout,result,*extra):
        if detail:assert (code,request,detail,flags,timeout)==(0x8002,0,0x4f415033,0,100)
        return super().SendMessageTimeout(w,code,request,0x4f415032 if detail else 0,
                                           flags,timeout,result,*extra)

    def Sleep(self,ms,*rest):
        rc=super().Sleep(ms,*rest)
        if self.session==12 and self.attempts and len(self.accepted)==self.after:
            assert ms==1 and not self.credits and not self.camera_active
            count=len(self.attempts)
            assert not self.yields or count>self.yields[-1][0]
            self.yields.append((count,self.video_acks,self.ms-self.attempts[0][2]))
            if self.video_acks and count>1:
                assert self.wave_opened and self.where is None
                self.inflight=self.video_acks
                self.where=self.yields[-1][2]
                self.camera_active=True
        return rc


def audit(allocations,dll,creds,ctx):
    ref=reference('r10-guide-matrix')['session']
    packets=tuple(emu.stress_frames(30,180,motion=True))
    digest=sha256()
    for f,_ in packets:
        digest.update(len(f).to_bytes(4,'little'))
        digest.update(f)
    assert digest.hexdigest()==ref['input_hash']
    result=[]
    for after in (1,3):
        g=YieldRear(dll,creds,ctx,[f for f,_ in packets[:36]],False,False)
        g.setup(after)
        g.mount()
        try:
            g.attach()
            assert g.run(g.entry,(BASE,0,0))==1
            assert g.authenticated and g.retired and g.replied and g.worker_closed and g.exited
            assert not (g.allocations or g.loaded or g.local_open or g.transfers or g.pipes or
                        g.wave_opened or g.wave_slots or g.handles or g.signals189 or g.camera_active)
            assert allocations=={(16,62052)} and set(g.published189)==set(g.names)
            assert g.where and g.where<250
            count=g.yields[-1][0]
            # The refusal budget survives ownership loss. Compare both
            # sessions, including all remaining driver errors on rejoin.
            assert 1<count<=10 and len(g.attempts)==g.budget==10
            assert [a[0] for a in g.attempts]==[12]*count+[13]*(10-count)
            assert g.session==13 and g.resets==2
            assert g.losses==[[12,count,g.inflight,g.where]]
            assert g.accepted==g.original[:after]+[g.next_block()*6] and g.credits==[6]
            assert [e[:3] for e in g.touch_reports]==list(g.gesture)
            assert g.video_acks==len(g.replies)==len(g.arrivals)==36
            assert not g.transition and g.focus_history==[(1,1),(1,0)]
            assert g.painted==list(range(36)) and g.projected==len(g.checks)==36
            assert sha256(repr(g.checks).encode()).hexdigest()==ref['cases'][0]['picture_order']
            result.append(dict(after=after,credited=g.session,refused=count,refused_after_rejoin=10-count,
                               yields=g.yields,video=g.video_acks,shown=g.projected,
                               touch=len(g.touch_reports),resets=g.resets))
        finally:
            print(after,g.yields,g.where,g.session,g.losses,g.transition,g.video_acks,g.attempts,
                  g.projected,g.credits,file=sys.stderr,flush=True)
    return dict(physical=False,input_hash=digest.hexdigest(),cases=result)


def run():
    if not __debug__ or sys.argv[1:] not in ([],['--display']):
        raise ValueError('fixed comparison')
    def observe(dll,*args):
        verify_handoff((dll.parent/'i30nav.dll').read_bytes(),R10)
        return checked(audit,dll,*args)
    with patch.object(driver,'guide_retry',rearm):
        result=verify(observe,swipe=True)
    assert not any(result[k] for k in ('installed','release','physical'))
    return result


if __name__=='__main__':
    print(json.dumps(run(),indent=2,allow_nan=False))
