"""Deny the second open after an idle release. Exercise USB and split profiles too."""
import json
from check190_split import both,BASE,emu,check
from check190_refusal import refusals
from check191_return import Repeat,repeat


class DenySecond(Repeat):
    preempt=False
    denied=0
    loss=0

    def waveOutOpen(self,handle,device,fmt,callback,instance,flags,*args):
        if not flags and self.resets:
            assert self.resets==1 and not self.wave_opened and not self.wave_slots
            assert not self.signals189.get(0x6203)
            self.denied+=1
            if not self.preempt:
                return 4
            self.camera_active=True
        return super().waveOutOpen(handle,device,fmt,callback,instance,flags,*args)

    def waveOutClose(self,*args):
        rc=super().waveOutClose(*args)
        if self.camera_active:
            assert self.denied and self.preempt
            self.camera_active=False
        return rc

    def waveOutWrite(self,*args):
        assert not self.camera_active and not self.denied
        return super().waveOutWrite(*args)

    def dispatch_secure(self,ch,flags,msg):
        if not ch and msg==bytes([0,19,8,3,16,1]):
            assert self.denied==1 and not self.loss
            self.loss+=1
            return
        return super().dispatch_secure(ch,flags,msg)


def denial(dll,creds,ctx,*,preempt=False):
    frames=[f for f,_ in emu.stress_frames(30,12,motion=True)]
    g=DenySecond(dll,creds,ctx,frames,False,False)
    g.preempt=preempt
    g.other=b'\x80\x0c'*320
    g.observations=[]
    g.mount()
    g.attach()
    assert g.run(g.entry,(BASE,0,0))==1
    assert g.authenticated and g.retired and g.replied and g.worker_closed and g.exited
    assert not (g.allocations or g.loaded or g.local_open or g.transfers or g.pipes or
                g.wave_opened or g.wave_slots or g.handles or g.signals189)
    assert g.projected==g.video_acks==len(g.checks)==len(set(g.checks))==12
    assert g.denied==g.loss==1 and not g.camera_active
    assert g.resets==g.published189.count('OASIS.77.Wave')==1+int(preempt)
    assert g.accepted==[g.guide*6] and g.credits==[6]
    assert g.observations==[(i,False) for i in (2,3,4,8,9)]
    return dict(rear=preempt,interrupted=g.denied,loss=g.loss,guide_acks=len(g.credits),
                accepted=len(g.accepted),video=g.projected,video_acks=g.video_acks)


def all_routes(*args):
    return dict(denied=denial(*args),rear=denial(*args,preempt=True),repeat=repeat(*args,released=True),
                picture_first=repeat(*args,released=True,picture_first=True),
                refused=refusals(*args),**both(*args))


if __name__=='__main__':
    print(json.dumps(check(all_routes,split=True,idle=True),indent=2))
