"""Local ARM receiver. A released USB prompt may finish during a focus request read."""
from hashlib import sha256
import json
import sys
from time import perf_counter_ns

from check_a011_bt import Return,BASE,Bench,emu,checked
from check_a011_source import installed_r8


class Edge(Return):
    header=None
    inject=False
    returned=False
    cancelled=False

    def SendMessageTimeout(self,window,code,request,detail,*args):
        if detail:
            assert (window,code,request,detail)==(0x9000,0x8002,0,0x4f415032)
        return super().SendMessageTimeout(window,code,request,0,*args)

    def waveOutWrite(self,*args):
        rc=super().waveOutWrite(*args)
        if len(self.accepted)==1:
            assert not rc and not self.header
            self.header=args[1]
            self.put(self.header+16,18)  # PREPARED | INQUEUE
        return rc

    def finish(self):
        assert self.header and self.word(self.header+16)==18 and self.wave_opened
        assert len(self.wave_slots)==16 and self.signals189.get(0x6203)
        self.put(self.header+16,3)
        self.header=None

    def bulk(self,pipe,callback,context,flag,size,data,pa):
        edge=self.inject and flag&0x80 and bool(self.pending)
        if edge:
            assert self.pending[:2]==bytes([0,11]) and self.video_acks==3
        rc=super().bulk(pipe,callback,context,flag,size,data,pa)
        if edge:
            assert rc and not self.released and self.credits==[6]
            self.finish()
            self.returned=True
            self.inject=False
        return rc

    def waveOutReset(self,*args):
        if self.header:
            assert self.when=='busy' and self.video_acks==3 and not self.released
            self.finish()
            self.cancelled=True
        return super().waveOutReset(*args)

    def send_video(self,index):
        self.sent=perf_counter_ns()
        if index==1:
            assert self.accepted==[self.guide*6] and self.credits==[6]
            self.service_frame(bytes([128,2]),6)
        if index==2 and self.when=='before':
            self.finish()
        if index==3:
            assert self.wave_opened==(self.when!='before')
            self.inject=self.when=='read'
            self.service_frame(bytes([0,18,8,4]))
        if index==4:
            assert self.released and not self.wave_opened and not self.header
            assert not self.signals189.get(0x6203) and not self.wave_slots and self.resets==1
            self.service_frame(bytes([0,18,8,1]))
        if index>=5:
            assert self.granted and self.wave_opened==bool(self.signals189.get(0x6203))
            assert len(self.wave_slots)==16*self.wave_opened
            if self.wave_opened:self.observed.append(index)
        if index==8 and self.next_guide:
            self.service_frame(bytes([128,1,8,13,16,0]),6)
            self.service_frame(bytes(10)+self.other,6)
        if index==9 and self.next_guide:
            assert self.credits==[6,6] and self.accepted[-1]==self.other*6
            self.service_frame(bytes([128,2]),6)
        Bench.send_video(self,index)


def run(allocations,dll,creds,ctx):
    frames=[f for f,_ in emu.stress_frames(30,12,motion=True)]
    rows=[]
    for when in ('before','read','busy'):
        for again in (False,True):
            g=Edge(dll,creds,ctx,frames.copy(),False,False)
            g.when=when
            g.next_guide=again
            g.other=b'\x80\x0c'*320
            g.observed=[]
            g.mount()
            g.attach()
            assert g.run(g.entry,(BASE,0,0))==1
            assert g.authenticated and g.retired and g.replied and g.worker_closed and g.exited
            assert not (g.allocations or g.loaded or g.local_open or g.transfers or g.pipes or
                        g.wave_opened or g.wave_slots or g.handles or g.signals189 or g.header or g.inject)
            assert g.released and g.granted and set(g.published189)==set(g.names)
            assert g.projected==g.video_acks==len(g.checks)==len(set(g.checks))==len(frames)
            assert allocations=={(16,62052)} and not g.camera_active
            assert g.accepted==[g.guide*6]+[g.other*6]*again and g.credits==[6]*(1+again)
            assert g.returned==(when=='read') and g.cancelled==(when=='busy')
            assert g.resets==g.published189.count('OASIS.77.Wave')
            rows.append(dict(when=when,next_guide=again,held=g.observed,resets=g.resets,
                             forced=g.cancelled,video=g.video_acks,guide_acks=len(g.credits),
                             picture=sha256(repr(g.checks).encode()).hexdigest()))
            print('lease',when,again,g.observed,g.resets,file=sys.stderr,flush=True)
    assert len({r['picture'] for r in rows})==1
    return rows


def original():
    rows=[]
    with installed_r8('Route205Packet',exercise=lambda *args:rows.extend(checked(run,*args))) as (_,files,raw):
        assert len(raw)==253440
    assert not files
    return dict(profile='A011-R8',physical=False,installed=False,cases=rows)


if __name__=='__main__':
    if not __debug__ or sys.argv[1:]:raise ValueError('fixed offline comparison only')
    print(json.dumps(original(),indent=2))
