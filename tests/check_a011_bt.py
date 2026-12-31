"""ARM split guide STOP -> peer focus release -> new BT music request.
Never infer actual Bluetooth speaker output from the virtual WaveOut lease.
"""
import json
import sys
from time import perf_counter_ns

from check190_split import Split,BASE,Bench,emu
from check205_arm import checked,candidate,verify
from check_a011_fault import run as fault


class Return(Split):
    error=None
    denied=0
    loss=0

    def waveOutOpen(self,handle,device,fmt,callback,instance,flags,*args):
        if not flags and self.error and self.resets:
            assert self.resets==1 and self.granted and self.video_acks>=8
            assert not self.wave_opened and not self.wave_slots and not self.signals189.get(0x6203)
            self.denied+=1
            if self.error=='deny':
                return 4
            self.camera_active=True
        return super().waveOutOpen(handle,device,fmt,callback,instance,flags,*args)

    def waveOutClose(self,*args):
        rc=super().waveOutClose(*args)
        if self.camera_active:
            assert self.denied==1 and self.error=='rear'
            self.camera_active=False
        return rc

    def waveOutWrite(self,*args):
        assert not self.denied and not self.camera_active
        return super().waveOutWrite(*args)

    released=False
    granted=False
    resets=0

    def waveOutReset(self,*args):
        self.resets+=1
        return super().waveOutReset(*args)

    def send_video(self,index):
        self.sent=perf_counter_ns()
        if index==1:
            assert self.credits==[6] and self.accepted==[self.guide*6]
            self.service_frame(bytes([128,2]),6)
        if index==3:
            assert self.resets==1 and not self.wave_opened and not self.wave_slots
            self.service_frame(bytes([0,18,8,4]))
        if index==4:
            assert self.released and not self.wave_opened
            self.service_frame(bytes([0,18,8,1]))
        if 5<=index<=8 or index>=10:
            assert self.granted and bool(self.signals189.get(0x6203))==self.wave_opened
            self.observed.append([index,self.wave_opened,len(self.wave_slots)])
        if index==8 and self.next_guide:
            self.service_frame(bytes([128,1,8,13,16,0]),6)
            self.service_frame(bytes(10)+self.other,6)
        if index==9 and self.next_guide and not self.error:
            assert self.credits==[6,6] and self.accepted[-1]==self.other*6
            self.service_frame(bytes([128,2]),6)
        Bench.send_video(self,index)

    def dispatch_secure(self,ch,flags,msg):
        if not ch and msg==bytes([0,19,8,3,16,1]):
            assert self.error and not self.loss and self.denied==1
            assert not self.wave_opened and not self.wave_slots and not self.signals189.get(0x6203)
            self.loss+=1
            return
        if not ch and msg==bytes([0,19,8,3,16,0]):
            assert flags==11 and not self.released and self.resets==1
            self.released=True
            return
        if not ch and msg==bytes([0,19,8,6,16,0]) and self.released:
            assert flags==11 and not self.granted
            self.granted=True
            return
        if ch==6 and msg==bytes([128,4,8,13,16,1]):
            assert self.credits==[6] and self.next_guide and self.granted
            self.credits.append(6)
            return
        return super().dispatch_secure(ch,flags,msg)


def run(allocations,dll,creds,ctx):
    frames=[f for f,_ in emu.stress_frames(30,12,motion=True)]
    rows=[]
    for next_guide,error in ((False,None),(True,None),(True,"deny"),(True,"rear")):
        g=Return(dll,creds,ctx,frames.copy(),False,False)
        g.next_guide=next_guide
        g.error=error
        g.other=b'\x80\x0c'*320
        g.observed=[]
        g.mount()
        try:
            g.attach()
        except Exception:
            print(g.credits,g.video_acks,g.observed,g.debug[-3:],file=sys.stderr)
            raise
        assert g.run(g.entry,(BASE,0,0))==1
        assert g.authenticated and g.retired and g.replied and g.worker_closed and g.exited
        assert not (g.allocations or g.loaded or g.local_open or g.transfers or g.pipes or
                    g.wave_opened or g.wave_slots or g.handles or g.signals189)
        assert g.released and g.granted and set(g.published189)==set(g.names)
        assert g.projected==g.video_acks==len(g.checks)==len(set(g.checks))==len(frames)
        new=next_guide and not error
        assert g.accepted==[g.guide*6]+[g.other*6]*new
        assert g.credits==[6]*(1+new) and g.resets==g.published189.count('OASIS.77.Wave')
        assert g.denied==g.loss==int(bool(error)) and not g.camera_active
        assert g.resets==1+int(new or error=='rear')
        assert allocations=={(16,62052)} and [x[0] for x in g.observed]==[5,6,7,8,10,11]
        assert all(n==held*16 for _,held,n in g.observed)
        assert all(not held for _,held,_ in g.observed)
        rows.append(dict(next_guide=next_guide,error=error,loss=g.loss,released=g.released,granted=g.granted,
                         observation=g.observed,opens=g.resets,acks=len(g.credits),
                         exact_pcm_bytes=sum(map(len,g.accepted)),video=g.projected,video_ack=g.video_acks))
    return rows


def suite(*args):
    paths=checked(run,*args)
    print('BT release/return, deny and preempt passed',file=sys.stderr,flush=True)
    pressure=checked(fault,*args)
    print('99 denials passed',file=sys.stderr,flush=True)
    return dict(paths=paths,pressure=pressure,regression205=verify(*args))


if __name__=='__main__':
    if not __debug__:raise RuntimeError('enabled checks required')
    print(json.dumps(candidate(suite),indent=2))
