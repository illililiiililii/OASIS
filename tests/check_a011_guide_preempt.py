"""Refused prompt interrupted by rear display ownership at the scheduler yield."""
from hashlib import sha256
import json
import sys
from check_a011_guide_retry import verify,checked
from check_a011_retry_rear import Interrupted,Moves,BASE,emu,base


class Wake(Interrupted):
    def setup(self,after,cut):
        Moves.setup(self,after,1)
        self.cut=cut
        self.probes=0
        self.where=None
        self.retry=None
        self.transition=[]
        self.painted=[]
        self.yields=[]
        # The full block still follows the ordinary first 33 ms video
        # boundary. Only the short tail hit the new one-tick path.
        self.elapsed=1 if after==3 else 33
        self.inflight=1
        self.refusals=2
        self.first=None

    def Sleep(self,ms,*rest):
        # Only the yield between an actual refused write and its retry.
        if self.session==12 and self.attempts and len(self.accepted)==self.after:
            assert not self.yields and not self.credits and ms==1
            self.yields.append(self.ms)
            self.inflight=self.video_acks
        return super().Sleep(ms,*rest)

    def video_reply(self,flags,message):
        if message[:2]==bytes([128,8]) and not self.transition and not self.camera_active:
            # The first retry can bisect the unsolicited grant and the
            # solicited confirmation, before the first video ACK. Preserve
            # the ordinary Mixed peer's exact two-message contract.
            index=len(self.focus_history)
            assert index in (0,1) and not self.video_acks and len(self.arrivals)==index
            assert flags==11 and message==bytes([128,8,8,1,16,1-index]),(flags,message)
            return Moves.video_reply(self,flags,message)
        return super().video_reply(flags,message)

    def waveOutWrite(self,dev,hdr,size,*args):
        if self.session==12 and self.attempts and self.first is None:
            self.first=(self.probes,self.ms-self.attempts[0][2])
            assert self.first[1]==self.elapsed and not self.cut
            assert bool(self.yields)==(self.after==3)
        return super().waveOutWrite(dev,hdr,size,*args)


def audit(allocations,dll,creds,ctx):
    ref=base.reference('r9-input-pressure')['session']
    packets=tuple(emu.stress_frames(30,180,motion=True))
    digest=sha256()
    for frame,_ in packets:
        digest.update(len(frame).to_bytes(4,'little'))
        digest.update(frame)
    assert digest.hexdigest()==ref['input_hash']
    frames=[f for f,_ in packets[:36]]
    rows=[]
    for after in (1,3):
        original,=(r for r in ref['cases'] if r['after']==after and r['refusals']==1)
        control=[]
        def case(cut):
            g=Wake(dll,creds,ctx,frames.copy(),False,False)
            g.setup(after,cut)
            g.mount()
            try:
                g.attach()
                assert g.run(g.entry,(BASE,0,0))==1
                assert g.authenticated and g.retired and g.replied and g.worker_closed and g.exited
                assert not (g.allocations or g.loaded or g.local_open or g.transfers or g.pipes or
                            g.wave_opened or g.wave_slots or g.handles or g.signals189 or g.camera_active)
                assert allocations=={(16,62052)} and set(g.published189)==set(g.names)
                assert len(g.attempts)==1
                assert g.yields==([g.attempts[0][2]] if after==3 else [])
                assert g.video_acks==len(g.replies)==len(g.arrivals)==36
                # As in the established early-window fixture, when rear
                # takes the second probe a picture is already in flight.
                # Its ACK is due. Display over the stock camera is forbidden.
                interrupted=after==1 and cut==2
                visible=[i for i in range(36) if not (interrupted and i==1)]
                assert g.painted==visible
                assert g.transition==(['native','projected'] if interrupted else [])
                assert g.focus_history==[(1,1),(1,0)]
                assert g.projected==len(g.checks)==len(set(g.checks))==len(visible)
                if not cut:
                    assert sha256(repr(g.checks).encode()).hexdigest()==original['picture_order']
                    control.extend(g.checks)
                assert g.checks==[control[i] for i in visible]
                assert [e[:3] for e in g.touch_reports]==list(g.gesture) and g.credits==[6]
                if not cut:
                    assert not g.losses and g.first[0]>0 and g.first[1]==g.elapsed and g.session==12
                    assert g.accepted==g.original and g.resets==1
                else:
                    assert g.first is None and g.where==g.elapsed and g.session==13
                    assert g.resets==2 and len(g.losses)==1 and g.losses[0][1]==1
                    assert g.accepted==g.original[:after]+[g.next_block()*6]
                print('verified',after,cut,g.first,g.where,g.session,file=sys.stderr,flush=True)
                rows.append(dict(after=after,probe=cut,expected_ms=g.elapsed,interrupted_ms=g.where,credited=g.session,
                                 painted=g.projected,video=g.video_acks,touch=len(g.touch_reports),resets=g.resets))
                return g.first
            except Exception:
                print('failed',after,cut,g.first,g.probes,g.where,g.yields,g.attempts,g.session,
                      g.losses,g.transition,g.video_acks,len(g.touch_reports),g.credits,file=sys.stderr,flush=True)
                raise
        count,_=case(0)
        assert count==6
        for cut in (2,1,3,4,5,6):case(cut)
    return dict(input_hash=digest.hexdigest(),clock=ref['clock'],cases=rows)


if __name__=='__main__':
    if not __debug__ or sys.argv[1:]:raise ValueError('fixed ARM trial')
    print(json.dumps(verify(lambda *args:checked(audit,*args)),indent=2,allow_nan=False))
