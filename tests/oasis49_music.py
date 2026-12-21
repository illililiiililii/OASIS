"""Active music at Samsung payload size, with and without WaveOut completions."""
import json
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
from oasis36_continuous import Continuous,Bench
from oasis48_pipeline import Stream,BASE,DEPS,run


class MusicRun(Stream):
    active=False
    loss=0
    writes=0
    sent=0

    def next_video(self):
        Bench.send_video(self,9)

    def send_video(self,index):
        if index!=9:return super().send_video(index)
        assert not self.samples
        self.active=True
        self.service_frame(bytes([128,2]),6)
        pcm=b''.join(self.packet(i) for i in range(1,406))
        self.samples.extend(pcm[i:i+3840] for i in range(0,len(pcm),3840))
        self.more()
        self.more()

    @staticmethod
    def packet(i):
        return struct.pack('<hh',i*47,-i*63)*2048

    def more(self):
        self.sent+=1
        stamp=((self.sent-1)*2048*1000000//48000).to_bytes(8,'big')
        self.service_frame(bytes(2)+stamp+self.packet(self.sent),4)
        if self.sent%45==0:self.service_frame(bytes([0,11,8,self.sent//45]))

    def dispatch_secure(self,ch,flags,msg):
        if self.active:
            if ch==0 and msg[:2]==bytes([0,12]):
                assert msg==bytes([0,12,8,len(self.progress)+1])
                self.progress.append(self.writes)
                return
            if ch==0 and msg==bytes([0,19,8,3,16,1]):
                self.loss+=1
                self.active=False
                self.service_frame(bytes([128,2]),4)
                Bench.send_video(self,9)
                return
            if ch==4 and msg[:2]==bytes([128,4]):
                assert msg==bytes([128,4,8,10,16,1])
                self.credits.append(ch)
                if self.sent<405:self.more()
                self.ms+=43
                return
        return super().dispatch_secure(ch,flags,msg)

    def waveOutWrite(self,dev,hdr,*args):
        rc=Continuous.waveOutWrite(self,dev,hdr,*args)
        if self.active:
            self.writes+=1
            if self.stall:
                self.put(hdr+16,18)
            if not self.samples:
                self.active=False
                self.next_video()
        return rc

    def waveOutReset(self,*args):
        for header in self.wave_slots:self.put(header+16,3)
        return super().waveOutReset(*args)


def trial(dll,creds,ctx,frames):
    for stall in (True,False):
        g=MusicRun(dll,creds,ctx,frames.copy(),False,False)
        g.mode='music'
        g.stall=stall
        g.checks,g.progress=[],[]
        g.plan(2,True)
        g.fragment=False
        g.mount()
        try:g.attach()
        finally:
            print(json.dumps(dict(stall=stall,music=g.sent,writes=g.writes,loss=g.loss,
                  pings=g.progress,credits=len(g.credits)-12,video=g.projected,
                  goodbye=g.replied,live=len(g.allocations))),flush=True)
        assert g.run(g.entry,(BASE,0,0))==1
        assert g.replied and g.retired and g.authenticated and g.video_acks==g.projected==12
        assert not g.loaded and not g.reserved and not g.allocations and not g.wave_slots
        assert all(h[2] for h in g.handles.values())
        if stall:
            assert g.writes==4 and g.loss==1
        else:
            assert g.credits[12:]==[4]*405 and len(g.progress)==9
            assert g.writes==864 and not g.samples and not g.loss


if __name__=='__main__':
    import sys
    if not __debug__:raise RuntimeError()
    with TemporaryDirectory(prefix='music49-') as tmp:
        run(Path(tmp),DEPS,True,candidate=trial,dev48='--baseline' in sys.argv,dev49='--baseline' not in sys.argv)
