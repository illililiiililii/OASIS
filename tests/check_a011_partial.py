"""Refusal after partial PCM output, before the first packet ACK. ARM R4 closed peer."""
import json
from hashlib import sha256

from check193_long import Long,BASE,emu
from check205_arm import checked,candidate


class Partial(Long):
    def SendMessageTimeout(self,*args):
        stamp=self.ms
        result=super().SendMessageTimeout(*args)
        if self.ms!=stamp:
            self.input_delays.append([stamp,self.ms-stamp,len(self.attempts),self.video_acks])
        return result

    def setup(self,after,budget):
        self.input_delays=[]
        super().setup([2048])
        self.after=after
        self.budget=budget
        self.losses=[]
        self.attempts=[]
        self.session=12
        self.resets=0
        self.original=[self.reference[i:i+3840] for i in range(0,len(self.reference),3840)]
        assert list(map(len,self.original))==[3840,3840,3840,768]

    def next_block(self):
        return (111*self.session).to_bytes(2,'little')*320

    def waveOutWrite(self,dev,hdr,size,*args):
        assert not self.credits and self.wave_opened and dev==0x4321 and size==32
        assert len(self.wave_slots)==16 and hdr in self.wave_slots and self.word(hdr+16)==2
        assert all(self.signals189.get(h) for h in range(0x6200,0x6204))
        idx=len(self.accepted) if self.session==12 else 0
        assert hdr==self.playback_base+20+32*idx and self.submitted==(1<<idx)-1
        assert self.word(hdr)==self.playback_base+612+3840*idx
        length=self.word(hdr+4)
        assert length==self.word(self.playback_base+544+4*idx)
        block=bytes(self.cpu.mem_read(self.word(hdr),length))
        assert block==(self.original[idx] if self.session==12 else self.next_block()*6)
        if len(self.accepted)==self.after and len(self.attempts)<self.budget:
            self.attempts.append((self.session,self.video_acks,self.ms))
            return 33
        self.accepted.append(block)
        self.submitted|=1<<idx
        self.put(hdr+16,3)
        self.submissions.append([self.video_acks,self.ms])
        return 0

    def waveOutReset(self,*args):
        self.resets+=1
        return super().waveOutReset(*args)

    def dispatch_secure(self,ch,flags,msg):
        if not ch and msg==bytes([0,19,8,3,16,1]):
            assert flags==11 and not self.credits and not self.wave_opened
            assert self.accepted==self.original[:self.after]
            assert not self.wave_slots and not self.signals189.get(0x6203)
            assert self.playback_base is None and self.resets==len(self.losses)+1
            assert self.attempts[-1][0]==self.session
            first=next(ms for s,_,ms in self.attempts if s==self.session)
            assert self.ms-first>=250
            self.losses.append([self.session,len(self.attempts),self.video_acks,self.ms-first])
            self.service_frame(bytes([128,2]),6)
            self.service_frame(bytes([0,18,8,3]))
            return
        if not ch and msg==bytes([0,19,8,2,16,0]) and self.losses:
            assert flags==11 and self.session==self.losses[-1][0] and self.wave_opened
            self.session+=1
            self.service_frame(bytes([128,1,8,self.session,16,0]),6)
            self.service_frame(bytes(10)+self.next_block(),6)
            return
        if ch==6 and msg[:2]==bytes([128,4]):
            assert msg==bytes([128,4,8,self.session,16,1])
            assert not self.credits and len(self.attempts)==self.budget
            expected=self.original if self.session==12 else self.original[:self.after]+[self.next_block()*6]
            assert self.accepted==expected
            self.credits.append(ch)
            self.close_prompt()
            return
        return super().dispatch_secure(ch,flags,msg)


def run(allocations,dll,creds,ctx,*,quick=False,extended=False):
    matrix=((3,0),(3,1),(1,1),(3,2),(3,3),(3,4),(1,4),(3,99),(1,99))
    if extended:
        assert not quick
        matrix+=tuple((after,n) for n in (5,6,7,8,9,10) for after in (1,3))
    return run_matrix(allocations,dll,creds,ctx,matrix[3:7] if quick else matrix)


def run_matrix(allocations,dll,creds,ctx,matrix):
    frames=[f for f,_ in emu.stress_frames(30,180,motion=True)]
    rows=[]
    for after,budget in matrix:
        n=180 if budget==99 else 36
        g=Partial(dll,creds,ctx,frames[:n],False,False)
        g.setup(after,budget)
        g.mount()
        try:
            g.attach()
            assert g.run(g.entry,(BASE,0,0))==1
            assert [e[:3] for e in g.touch_reports]==list(g.gesture)
            assert g.authenticated and g.retired and g.replied and g.worker_closed and g.exited
            assert not (g.allocations or g.loaded or g.local_open or g.transfers or g.pipes or
                        g.wave_opened or g.wave_slots or g.handles or g.signals189)
            assert g.projected==g.video_acks==len(g.checks)==len(set(g.checks))==n
            assert set(g.published189)==set(g.names) and g.credits==[6]
            assert g.resets==len(g.losses)+1==g.published189.count('OASIS.77.Wave')
            assert allocations=={(16,62052)} and len(g.attempts)==budget
            assert g.session==12+len(g.losses)
            if budget<=1:assert not g.losses
            if budget==99:assert g.losses
            if g.losses:assert g.session>12 and g.accepted!=g.original
        except Exception:
            import sys
            print(after,budget,g.video_acks,len(g.accepted),g.credits,len(g.attempts),
                  g.losses[-2:],g.debug[-3:],file=sys.stderr)
            raise
        rows.append(dict(after=after,refusals=budget,losses=g.losses,accepted_session=g.session,
                         original_complete=g.session==12,acknowledgements=len(g.credits),
                         refusal_times=[t for t in g.attempts if t[0]==12],
                         normal_playback_pass=g.accepted==g.original and g.session==12,
                         accepted_bytes=sum(map(len,g.accepted)),resets=g.resets,
                         sha256=sha256(b''.join(g.accepted)).hexdigest(),video_ack=g.video_acks,
                         last_output_by_ack=g.submissions[-1][0],touches=g.input_delays,resources_released=True))
    assert len({r['sha256'] for r in rows if r['original_complete']})==1
    assert all(r['original_complete']==r['normal_playback_pass'] for r in rows)
    return rows


if __name__=='__main__':
    from check_a011_source import pinned_r4
    with pinned_r4():
        print(json.dumps(candidate(lambda *args:checked(run,*args)),indent=2))
