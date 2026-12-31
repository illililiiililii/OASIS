"""Closed ARM. Interrupt each display-ownership check on R8's last-window retry."""
from hashlib import sha256
import json
import sys

from check_a011_moves import Moves,base
from check_a011_partial import BASE,emu,checked
from check_a011_source import installed_r8


WINDOWS={'r8':(5,208,2),'early':(2,33,1),'late':(6,208,2)}


class Interrupted(Moves):
    def setup(self,after,cut,window):
        self.refusals,self.elapsed,self.inflight=WINDOWS[window]
        super().setup(after,self.refusals)
        self.cut=cut
        self.probes=0
        self.where=None
        self.retry=None
        self.transition=[]
        self.painted=[]

    def StretchDIBits(self,*args):
        assert not self.camera_active and self.transition!=['native']
        self.painted.append(self.video_acks)
        return super().StretchDIBits(*args)

    def WaitForSingleObject(self,h,timeout,*args):
        if (h==22 and self.session==12 and len(self.attempts)==self.refusals-1 and
                self.ms-self.attempts[0][2]>=self.elapsed and not self.camera_active):
            self.probes+=1
            if self.probes==self.cut:
                assert self.wave_opened and len(self.accepted)==self.after and not self.credits
                self.where=self.ms-self.attempts[0][2]
                self.camera_active=True
        return super().WaitForSingleObject(h,timeout,*args)

    def waveOutWrite(self,*args):
        assert not self.camera_active
        if self.session==12 and len(self.attempts)==self.refusals-1:
            self.retry=(self.probes,self.ms-self.attempts[0][2])
        return super().waveOutWrite(*args)

    def video_reply(self,flags,message):
        if self.where is not None and message[:2]==bytes([128,8]):
            assert flags==11 and len(message)==6, (flags,message)
            if self.camera_active:
                assert not self.transition and message==bytes([128,8,8,2,16,1])
                assert self.video_acks==self.inflight and len(self.arrivals)==self.inflight+1
                self.transition.append('native')
            else:
                assert self.transition==['native'] and message==bytes([128,8,8,1,16,0])
                assert self.video_acks==self.inflight+1 and len(self.arrivals)==self.inflight+2
                self.transition.append('projected')
            return
        return super().video_reply(flags,message)

    def dispatch_secure(self,ch,flags,msg):
        if self.camera_active and not ch and msg==bytes([0,19,8,3,16,1]):
            # A rear interruption is immediate, unlike the 250 ms deadline
            # for repeated output refusals. The old packet gets no credit.
            assert flags==11 and self.session==12 and not self.losses
            assert self.accepted==self.original[:self.after] and not self.credits
            assert not self.wave_slots and not self.wave_opened and not self.signals189.get(0x6203)
            assert self.playback_base is None and self.resets==1
            assert self.ms-self.attempts[0][2]==self.where<250
            self.losses.append([self.session,len(self.attempts),self.video_acks,self.where])
            self.camera_active=False
            self.service_frame(bytes([128,2]),6)
            if self.transition:self.service_frame(bytes([128,7,16,1]),3)
            self.service_frame(bytes([0,18,8,3]))
            return
        return super().dispatch_secure(ch,flags,msg)


def run(allocations,dll,creds,ctx,*,window='r8'):
    refusals,elapsed,inflight=WINDOWS[window]
    packets=tuple(emu.stress_frames(30,180,motion=True))
    digest=sha256()
    for frame,_ in packets:
        digest.update(len(frame).to_bytes(4,'little'))
        digest.update(frame)
    ref=base.reference('r7-last-window')
    assert digest.hexdigest()==ref['input_hash']
    frames=[f for f,_ in packets[:36]]
    rows=[]
    for after in (3,1):
        row,=(x for x in ref['cases'] if x['after']==after and x['refusals']==5)
        control=[]
        def case(cut):
            g=Interrupted(dll,creds,ctx,frames.copy(),False,False)
            g.setup(after,cut,window)
            g.mount()
            try:
                g.attach()
                assert g.run(g.entry,(BASE,0,0))==1
                assert g.authenticated and g.retired and g.replied and g.worker_closed and g.exited
                assert not (g.allocations or g.loaded or g.local_open or g.transfers or g.pipes or
                            g.wave_opened or g.wave_slots or g.handles or g.signals189 or g.camera_active)
                assert allocations=={(16,62052)} and set(g.published189)==set(g.names)
                assert g.video_acks==len(g.replies)==len(g.arrivals)==36
                # Only probe 2 hands the screen to stock across an in-flight AU.
                # Its credit is due but displaying it over stock is forbidden.
                visible=[i for i in range(36) if not (cut==2 and i==inflight)]
                assert g.painted==visible, g.painted
                assert g.projected==len(g.checks)==len(set(g.checks))==len(visible)
                if not cut:
                    assert sha256(repr(g.checks).encode()).hexdigest()==row['picture_order']
                    control.extend(g.checks)
                assert g.checks==[control[i] for i in visible]
                assert [e[:3] for e in g.touch_reports]==list(g.gesture)
                assert g.credits==[6] and len(g.attempts)==refusals
                if not cut:
                    assert g.retry and g.retry[0]>0 and g.retry[1]==elapsed
                    assert not g.losses and g.accepted==g.original and g.session==12
                    assert sha256(b''.join(g.accepted)).hexdigest()==row['sha256']
                else:
                    assert g.retry is None and g.where==elapsed and g.session==13
                    assert g.resets==2 and len(g.losses)==1 and g.losses[0][1]==refusals-1
                    assert g.accepted==g.original[:after]+[g.next_block()*6]
                assert g.transition==(['native','projected'] if cut==2 else [])
                rows.append(dict(after=after,probe=cut,at_ms=g.where,credited=g.session,transition=g.transition,
                             painted=g.projected,video=g.video_acks,touch=len(g.touch_reports),resets=g.resets))
                print('verified',after,cut,g.retry,g.where,g.session,file=sys.stderr,flush=True)
                return g.retry
            except Exception:
                print('failed',after,cut,g.probes,g.retry,g.where,g.session,g.losses,g.transition,
                      g.video_acks,len(g.touch_reports),g.credits,file=sys.stderr,flush=True)
                raise
        count,_=case(0)
        assert count==6
        for cut in range(1,count+1):case(cut)
    return dict(physical=False,installed=False,profile='A011-R8' if window=='r8' else 'input-'+window,input_hash=digest.hexdigest(),
                clock=ref['clock'],cases=rows)


def audit():
    data={}
    def exercise(*args):
        data.update(checked(run,*args))
    with installed_r8('Route205Packet',exercise=exercise) as (_,files,raw):
        assert len(raw)==253440
    assert not files
    return data


if __name__=='__main__':
    if not __debug__ or sys.argv[1:]:raise ValueError('fixed offline experiment only')
    print(json.dumps(audit(),indent=2))
