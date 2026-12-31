"""Packet length trial. Require the unpadded transmitted PCM down to the last frame."""
import json
import sys
from hashlib import sha256
from check193_long import Long,BASE,emu,check


class Exact(Long):
    deny=False
    refused=None

    def waveOutPrepareHeader(self,dev,hdr,size,*args):
        assert self.word(hdr+4)==3840
        return super().waveOutPrepareHeader(dev,hdr,size,*args)

    def waveOutWrite(self,dev,hdr,size,*args):
        assert self.wave_opened and dev==0x4321 and hdr in self.wave_slots and size==32
        assert all(self.signals189.get(h) for h in range(0x6200,0x6204))
        idx,rem=divmod(hdr-self.playback_base-20,32)
        slots=self.slot_count
        assert slots in (4,8,16) and len(self.wave_slots)==slots
        assert idx==len(self.accepted)%slots and rem==0
        flags=self.word(hdr+16)
        assert flags==(3 if self.submitted&(1<<idx) else 2)
        pos=self.word(hdr)
        reserve=getattr(self,'reserve205',False)
        assert pos==self.playback_base+(612 if reserve else 20+32*slots)+3840*idx
        length=self.word(hdr+4)
        assert length==self.word(self.playback_base+(544 if reserve else 20+slots*(32+3840)+12)+4*idx)
        assert length in range(192,3841,192)
        data=bytes(self.cpu.mem_read(pos,length))
        if self.deny and length<3840 and self.refused is None:
            self.refused=(idx,data,len(self.credits))
            return 33
        if self.refused:
            assert self.refused==(idx,data,len(self.credits))
            self.refused=False
        self.accepted.append(data)
        self.submitted|=1<<idx
        self.put(hdr+16,3)
        self.submissions.append([self.video_acks,self.ms])
        return 0

    def LocalFree(self,h,*args):
        if h!=getattr(self,'playback_base',None):
            return super().LocalFree(h,*args)
        size,mapped,zero_init=self.allocations[h]
        slots=self.slot_count
        assert slots in (4,8,16) and zero_init and size==20+slots*(32+3840)+12+4*slots
        assert not self.wave_opened and not self.wave_slots
        assert self.word(h)==self.word(h+8)==0
        assert bytes(self.cpu.mem_read(h+size-12-4*slots,8))==bytes(8)
        assert self.word(h+size-4-4*slots)==self.submitted
        self.submitted=0
        self.cpu.mem_unmap(h,mapped)
        del self.allocations[h]
        self.playback_base=None
        return 0

    def dispatch_secure(self,ch,flags,msg):
        if ch==6 and msg[:2]==bytes([128,4]):
            end=sum(map(len,self.packets[:len(self.credits)+1]))*6
            assert b''.join(self.accepted)==self.reference[:end],(end,list(map(len,self.accepted)))
        return super().dispatch_secure(ch,flags,msg)


def one(dll,creds,ctx,size,count,deny,*,peer=Exact,nframes=42,held_at_end=False):
    assert nframes in (36,42)
    sizes=[size]*count if isinstance(size,int) else list(size)
    assert len(sizes)==count
    frames=[f for f,_ in emu.stress_frames(30,nframes,motion=True)]
    g=peer(dll,creds,ctx,frames,False,False)
    g.deny=deny
    g.setup(sizes)
    g.mount()
    g.attach()
    assert g.run(g.entry,(BASE,0,0))==1
    assert g.authenticated and g.retired and g.replied and g.worker_closed and g.exited
    assert not (g.allocations or g.loaded or g.local_open or g.transfers or g.pipes or
                g.wave_opened or g.wave_slots or g.handles or g.signals189)
    assert g.projected==g.video_acks==len(g.checks)==len(set(g.checks))==nframes
    assert set(g.published189)==set(g.names)
    lengths=[]
    for n in sizes:
        lengths.extend([3840]*(n//640)+([n%640*6] if n%640 else []))
    assert list(map(len,g.accepted))==lengths and g.credits==[6]*count and g.held[-1] is held_at_end
    assert g.windows[-1][0]<nframes and g.submissions[-1][0]>0
    assert not deny or g.refused is False
    data=b''.join(g.accepted)
    assert data==g.reference and len(data)==sum(sizes)*6
    return dict(size=size,count=count,denied_once=deny,all_ack_after_output=True,video=nframes,
                bytes=len(data),blocks=len(lengths),sha256=sha256(data).hexdigest(),
                last_credit=g.windows[-1],last_held=max(i for i,v in enumerate(g.held) if v))


if __name__=='__main__':
    if sys.argv[1:] not in ([],['more'],['same']):raise ValueError('unknown profile')
    def group(*args):
        cases=[(2048,10,False),(2048,12,False),(2048,7,True)] if len(sys.argv)==1 else [
            (n,count,False) for n,count in ((640,8),(1280,6),(1536,5),(2048,5),
                                           (2048,6),(2048,7),(2048,8),(2048,9))]
        return [one(*args,*case,nframes=36 if sys.argv[1:]==['same'] else 42) for case in cases]
    print(json.dumps(check(group,split=True,idle=True,packet=True),indent=2))
