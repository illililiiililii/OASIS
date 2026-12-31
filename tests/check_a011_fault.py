"""Continuous device refusal on the A011-R1 receiver profile. Closed peer only."""
import json
from check193_long import Long,BASE,emu
from check205_arm import checked,candidate


class Recovery(Long):
    def setup(self,budget):
        super().setup([640])
        self.budget=budget
        self.attempts=[]
        self.losses=[]
        self.resets=0
        self.session=12
        self.guide=self.block()

    def block(self):
        return (self.session*111).to_bytes(2,'little')*320

    def waveOutWrite(self,dev,hdr,size,*args):
        assert self.wave_opened and dev==0x4321 and hdr in self.wave_slots and size==32
        assert all(self.signals189.get(h) for h in range(0x6200,0x6204))
        assert len(self.wave_slots)==16 and self.word(hdr+16)==2
        assert hdr==self.playback_base+20 and self.word(hdr+4)==3840
        assert bytes(self.cpu.mem_read(self.word(hdr),3840))==self.block()*6
        assert not self.credits and not self.accepted and not self.submitted
        self.attempts.append((self.session,self.video_acks,self.ms))
        if len(self.attempts)<=self.budget:
            return 33
        return super().waveOutWrite(dev,hdr,size,*args)

    def waveOutReset(self,*args):
        self.resets+=1
        return super().waveOutReset(*args)

    def dispatch_secure(self,ch,flags,msg):
        if not ch and msg==bytes([0,19,8,3,16,1]):
            assert not self.credits and not self.accepted and not self.wave_opened
            assert not self.wave_slots and not self.signals189.get(0x6203)
            assert self.playback_base is None and self.resets==len(self.losses)+1
            assert self.attempts[-1][0]==self.session and len(self.attempts)<=self.budget
            self.losses.append([self.session,len(self.attempts),self.video_acks,self.ms])
            self.service_frame(bytes([128,2]),6)
            self.service_frame(bytes([0,18,8,3]))
            return
        if not ch and msg==bytes([0,19,8,2,16,0]) and self.losses:
            assert self.session==self.losses[-1][0] and self.wave_opened
            self.session+=1
            self.service_frame(bytes([128,1,8,self.session,16,0]),6)
            self.service_frame(bytes(10)+self.block(),6)
            return
        if ch==6 and msg[:2]==bytes([128,4]):
            assert msg==bytes([128,4,8,self.session,16,1])
            assert not self.credits and self.accepted==[self.block()*6]
            self.credits.append(ch)
            self.close_prompt()
            return
        return super().dispatch_secure(ch,flags,msg)


def run(allocations,dll,creds,ctx):
    frames=[f for f,_ in emu.stress_frames(30,180,motion=True)]
    rows=[]
    for budget in (0,99):
        g=Recovery(dll,creds,ctx,frames.copy(),False,False)
        g.setup(budget)
        g.mount()
        try:
            g.attach()
        except Exception:
            print(g.losses,g.attempts[-3:],g.video_acks,g.credits,g.debug[-3:],flush=True)
            raise
        assert g.run(g.entry,(BASE,0,0))==1
        assert g.authenticated and g.retired and g.replied and g.worker_closed and g.exited
        assert not (g.allocations or g.loaded or g.local_open or g.transfers or g.pipes or
                    g.wave_opened or g.wave_slots or g.handles or g.signals189)
        assert g.projected==g.video_acks==len(g.checks)==len(set(g.checks))==len(frames)
        assert set(g.published189)==set(g.names) and g.credits==[6]
        assert len(g.attempts)==budget+1 and g.accepted==[g.block()*6]
        assert g.resets==len(g.losses)+1==g.published189.count('OASIS.77.Wave')
        assert allocations=={(16,62052)}
        assert g.session==12+len(g.losses)
        start=0
        for index,(session,end,video,tick) in enumerate(g.losses):
            segment=g.attempts[start:end]
            assert segment and all(row[0]==session==12+index for row in segment)
            assert 250<=tick-segment[0][2] and video>=segment[-1][1]
            assert g.attempts[end][0]==session+1 and g.attempts[end][2]>=tick
            start=end
        assert all(row[0]==g.session for row in g.attempts[start:])
        assert not budget or (g.losses and 0<g.attempts[-1][1]<g.video_acks)
        rows.append(dict(denied=budget,losses=g.losses,accepted=g.attempts[-1],resets=g.resets,
                         refused_by_video_120=sum(v<120 for _,v,_ in g.attempts[:budget]),
                         accepted_by_video_120=g.attempts[-1][1]<120,
                         rejected_acks=0,worker_closed=g.worker_closed,resources_released=True,
                         video=g.projected,video_acks=g.video_acks,guide_acks=len(g.credits)))
    return rows


if __name__=='__main__':
    if not __debug__:raise RuntimeError('enabled checks required')
    print(json.dumps(candidate(lambda *args:checked(run,*args)),indent=2))
