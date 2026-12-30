"""A short header can stay owned across a wrap or the final STOP."""
import json
from check196_fragment import Exact,one,check


class Delayed(Exact):
    owned=None
    released=0
    observations197=None
    target=12

    def waveOutWrite(self,dev,hdr,size,*args):
        assert not self.owned or hdr!=self.owned[0]
        rc=super().waveOutWrite(dev,hdr,size,*args)
        if not rc and len(self.accepted)==self.target:
            assert not self.owned and not self.released and self.word(hdr+4)==768
            pos=self.word(hdr)
            self.owned=hdr,pos,bytes(self.cpu.mem_read(pos,3840))
            self.observations197=[]
            self.put(hdr+16,19)
        return rc

    def send_video(self,index):
        if self.owned:
            hdr,pos,data=self.owned
            assert self.wave_opened and self.signals189[0x6203] and hdr in self.wave_slots
            assert self.word(hdr)==pos and self.word(hdr+4)==768
            assert bytes(self.cpu.mem_read(pos,3840))==data
            self.observations197.append([index,len(self.accepted),self.word(hdr+16)])
            if len(self.observations197)==3:
                self.put(hdr+16,2)
            if len(self.observations197)==4:
                self.put(hdr+16,3)
                self.owned=None
                self.released+=1
        super().send_video(index)

    def waveOutReset(self,*args):
        assert self.released==1 and not self.owned and len(self.observations197)==4
        assert [e[2] for e in self.observations197]==[19,19,19,2]
        type(self).seen=self.observations197
        return super().waveOutReset(*args)


class AtEnd(Delayed):
    target=24


def run(*args):
    results=[]
    for peer in (Delayed,AtEnd):
        # Slots 0..3 receive 20/20/20/4 ms, then slot 3 must accept 20 ms.
        sizes=[2048]*3+[1280,1280]+[2048]*2
        r=one(*args,sizes,len(sizes),False,peer=peer)
        assert r['blocks']==24
        assert max(t[1] for t in peer.seen)<=peer.target+3
        if peer is Delayed:assert peer.seen[-1][1]==15
        results.append(dict(**r,owned_at=peer.target,observed=peer.seen))
    assert results[0]['sha256']==results[1]['sha256']
    return results


if __name__=='__main__':
    print(json.dumps(check(run,split=True,idle=True,packet=True),indent=2))
