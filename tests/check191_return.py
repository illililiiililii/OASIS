"""Two distinct guide sessions with a single grant. No USB music or real phone."""
import json
from time import perf_counter_ns

from check190_split import Split,BASE,check,emu,Bench


class Repeat(Split):
    header=None
    delayed=False
    picture_first=False
    resets=0

    def waveOutReset(self,*args):
        # A STOP alone must never cut off a driver-owned sample.
        assert self.header is None
        self.resets+=1
        return super().waveOutReset(*args)

    def waveOutWrite(self,*args):
        rc=super().waveOutWrite(*args)
        if self.delayed and len(self.accepted)==1:
            self.header=args[1]
            self.put(self.header+16,18)
        return rc

    def send_video(self,index):
        self.sent=perf_counter_ns()
        # The next observation is triggered by this picture's ACK.
        # In picture-first order it may precede consumption of the STOP.
        if self.picture_first:
            Bench.send_video(self,index)
        if index in (1,7):
            self.service_frame(bytes([128,2]),6)
        if not self.picture_first:
            Bench.send_video(self,index)
        if index in (2,3,4,8,9):
            assert bool(self.signals189.get(0x6203))==self.wave_opened
            self.observations.append((index,self.wave_opened))
        if index==2 and self.delayed:
            assert self.wave_opened and self.header
            self.put(self.header+16,2)
        if index==3 and self.delayed:
            assert self.wave_opened and self.header
            self.put(self.header+16,3)
            self.header=None
        if index==5:
            self.service_frame(bytes([128,1,8,13,16,0]),6)
            self.service_frame(bytes(10)+self.other,6)

    def dispatch_secure(self,ch,flags,msg):
        if ch==6 and msg==bytes([128,4,8,13,16,1]):
            assert self.credits==[6]
            self.credits.append(6)
            return
        return super().dispatch_secure(ch,flags,msg)


def repeat(dll,creds,ctx,*,released=False,picture_first=False):
    results=[]
    for delayed in (False,True):
        frames=[f for f,_ in emu.stress_frames(30,12,motion=True)]
        g=Repeat(dll,creds,ctx,frames,False,False)
        g.other=b'\x80\x0c'*320
        g.delayed=delayed
        g.picture_first=picture_first
        g.observations=[]
        g.mount()
        try:
            g.attach()
        except Exception:
            print(g.credits,g.observations,g.debug[-5:],flush=True)
            raise
        assert g.run(g.entry,(BASE,0,0))==1
        assert g.authenticated and g.retired and g.replied and g.worker_closed and g.exited
        assert not (g.allocations or g.loaded or g.local_open or g.transfers or g.pipes or
                    g.wave_opened or g.wave_slots or g.handles or g.signals189)
        assert g.projected==g.video_acks==len(g.checks)==len(set(g.checks))==12
        assert set(g.published189)==set(g.names) and g.credits==[6,6]
        assert g.accepted==[g.guide*6,g.other*6],(delayed,g.credits,g.observations,
            [(len(x),x[:2].hex(),x==g.guide*6,x==g.other*6) for x in g.accepted])
        assert g.observations==[(i,not released or (delayed and i<4) or (picture_first and i in (2,8)))
                                for i in (2,3,4,8,9)],g.observations
        assert g.resets==g.published189.count('OASIS.77.Wave')==1+int(released)
        results.append(dict(delayed=delayed,wave=g.observations,closes=g.resets,
                            pcm_bytes=list(map(len,g.accepted)),guide_acks=len(g.credits),
                            distinct_video=len(set(g.checks)),video_acks=g.video_acks))
    return results


if __name__=='__main__':
    import sys
    if sys.argv[1:]==['release']:
        print(json.dumps(check(lambda *args:repeat(*args,released=True),split=True,idle=True),indent=2))
    elif sys.argv[1:]==['prior-picture']:
        print(json.dumps(check(lambda *args:repeat(*args,picture_first=True),split=True),indent=2))
    elif len(sys.argv)==1:
        # Deliberately fails the exact PCM assertion on the old build.
        print(json.dumps(check(repeat,split=True),indent=2))
    else:
        raise ValueError('choose original or release')
