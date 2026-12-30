"""Compare cursor wrap, delayed STOP and single denial on the identical ARM receiver."""
import json
import sys
from check196_fragment import Exact,one
from check199_trace import observed


def trial(dll,creds,ctx,depth):
    class Wrapped(Exact):
        frozen=None
        returned=False
        target=4

        def __init__(self,*args):
            super().__init__(*args)
            self.slot_count=depth
            self.probes=[]

        def waveOutWrite(self,dev,h,size,*args):
            if self.frozen:
                assert h!=self.frozen[0]
            rc=super().waveOutWrite(dev,h,size,*args)
            if not rc and len(self.accepted)==self.target:
                assert not self.frozen and not self.returned and self.word(h+4)==768
                pos=self.word(h)
                self.frozen=(h,pos,bytes(self.cpu.mem_read(pos,3840)))
                self.put(h+16,19)
            return rc

        def send_video(self,index):
            if self.frozen:
                h,pos,saved=self.frozen
                assert self.wave_opened and self.signals189[0x6203] and h in self.wave_slots
                assert self.word(h)==pos and self.word(h+4)==768
                assert bytes(self.cpu.mem_read(pos,3840))==saved
                assert len(self.accepted)<self.target+depth
                if len(self.accepted)==min(self.target+depth-1,48):
                    self.probes.append([index,len(self.accepted),self.word(h+16)])
                    if len(self.probes)==1:self.put(h+16,2)
                    if len(self.probes)==2:
                        self.put(h+16,3)
                        self.frozen=None
                        self.returned=True
            return super().send_video(index)

        def waveOutReset(self,*args):
            assert self.returned and self.frozen is None
            assert [x[2] for x in self.probes]==[19,2]
            type(self).observed=self.probes
            return super().waveOutReset(*args)

    class Tail(Wrapped):
        target=48

    class Refuse(Exact):
        def __init__(self,*args):
            super().__init__(*args)
            self.slot_count=depth

    result={}
    for label,peer in [('wrap',Wrapped),('tail',Tail),('refuse',Refuse)]:
        row=one(dll,creds,ctx,2048,12,peer is Refuse,peer=peer)
        if peer is not Refuse:
            row['ownership']=peer.observed
        result[label]=row
    assert len({r['sha256'] for r in result.values()})==1
    return dict(headers=depth,playback_bytes=32+3876*depth,**result)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('enabled checks required')
    depth=int(sys.argv[1])
    if depth not in (4,8,16):raise ValueError('unknown depth')
    r=observed(lambda *a:trial(*a,depth),packet=True,trace=True,rejoin=True,slots=True,
               reserve_depth=depth if depth!=4 else None)
    print(json.dumps(r,indent=2))
