"""Compare BT marker absence and USB selection on the same isolated receiver."""
import json
from time import perf_counter_ns
from check188_worker import check,emu
from check189_session import Observed,session
from oasis47_video import Phone,BASE
from measure_ce_pipeline import Bench,THREAD


class Split(Observed,Phone):
    names=('OASIS.61.Service','OASIS.96.MusicBT.GuideUSB','OASIS.77.Monitor','OASIS.77.Wave','OASIS.61.SW')
    worker_closed=False

    def __init__(self,*args):
        self.instances=[]
        super().__init__(*args)
        assert self.optional_channels==[2,4,6]
        self.optional_channels.remove(4)
        self.user_exit,self.slot_count,self.mode=True,4,'scalar'
        self.ack_ms,self.checks=[],[]
        self.guide=b'\x70\x17'*320

    def GetFileAttributesW(self,path,*args):
        if self.text(path)==r'\DiskA3\i30-aa-usb-audio.opt':
            self.event_error=2
            return 0xffffffff
        return super().GetFileAttributesW(path,*args)

    def CloseHandle(self,h,*args):
        result=super().CloseHandle(h,*args)
        if h==THREAD:
            assert result and self.exited and not self.worker_closed
            self.worker_closed=True
        return result

    def send_video(self,index):
        self.sent=perf_counter_ns()
        Bench.send_video(self,index)
        if index==1:
            self.service_frame(bytes([128,2]),6)

    def dispatch_secure(self,ch,flags,msg):
        assert ch!=4
        if not ch and msg==bytes([0,19,8,6,16,0]):
            self.service_frame(bytes([0,7,8,0,16,6]),6,4)
            return
        if ch==6:
            if msg==bytes([0,8,8,0]):
                self.service_frame(bytes([128,0,8,1]),6)
            elif msg[:2]==bytes([128,3]):
                self.service_frame(bytes([128,1,8,12,16,0]),6)
                self.service_frame(bytes(10)+self.guide,6)
            else:
                assert msg==bytes([128,4,8,12,16,1]) and not self.credits
                self.credits.append(ch)
                self.service_frame(bytes([0,7,8,0,16,3]),3,4)
            return
        return super().dispatch_secure(ch,flags,msg)


def exercise(dll,creds,ctx):
    frames=[f for f,_ in emu.stress_frames(30,12,motion=True)]
    g=Split(dll,creds,ctx,frames,False,False)
    g.mount()
    try:
        g.attach()
    except Exception:
        print(g.debug[-6:],g.credits,g.projected,len(g.accepted),g.published189,flush=True)
        raise
    assert g.run(g.entry,(BASE,0,0))==1
    assert g.authenticated and g.retired and g.replied and g.worker_closed and g.exited
    assert not (g.allocations or g.loaded or g.local_open or g.transfers or g.pipes or
                g.wave_opened or g.wave_slots or g.handles or g.signals189)
    assert g.projected==g.video_acks==len(g.checks)==len(set(g.checks))==12
    assert set(g.published189)==set(g.names) and g.credits==[6]
    assert g.accepted==[g.guide*6]
    return dict(channels=[c.id for c in g.services.channels],guide_pcm=len(g.accepted[0]),
                guide_ack=len(g.credits),video=g.projected,acks=g.video_acks,
                route=g.published189,worker_closed=g.worker_closed)


def both(dll,creds,ctx):
    bt=exercise(dll,creds,ctx)
    return dict(split=bt,usb=session(dll,creds,ctx))


if __name__=='__main__':
    print(json.dumps(check(both,split=True),indent=2))
