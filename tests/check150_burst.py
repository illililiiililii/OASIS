"""Isolated CE, real service path, one credit. No transport fault injection."""
from check104_external import Waiting,v

SIZES=(2048,)*10+(640,640)
INTERVAL=(v.GUEST_TICKS_PER_SECOND*24+999)//1000


def packets(tone,sizes=SIZES):
    if not __debug__ or sizes not in (SIZES,SIZES[::-1]) or len(tone)!=648 or tone[:8]!=bytes(8):
        raise ValueError('require the closed 20 ms pilot')
    # Split a continuous marker on the peer, not on a mix-period boundary.
    assert sum(SIZES)==34*640
    pcm=tone[8:]*34
    parts=[]
    for size in sizes:
        parts.append(bytes(8)+pcm[:size])
        pcm=pcm[size:]
    assert not pcm and b''.join(p[8:] for p in parts)==tone[8:]*34
    return parts


class Burst(Waiting):
    sizes=SIZES
    def __init__(self,ctx):
        super().__init__(ctx)
        self.burst=packets(self.guide,self.sizes)
        self.count150=0

    def pump_playback(self):
        if self.mode!='prompt':
            return super().pump_playback()
        if self.quiescing or self.due is None or self.clock()<self.due or self.guide_busy:
            return
        assert self.count150==self.guide_acks==len(self.guided_at)<len(self.burst)
        self.guide_busy=True
        self.guided_at.append([self.clock(),self.acks])
        self.send(0,self.burst[self.count150],channel=6)
        self.count150+=1
        self.due=self.clock()+INTERVAL

    def evidence(self):
        return dict(super().evidence(),payload_bytes=self.sizes,min_interval_ticks=INTERVAL,
                    sent=self.count150)


class Last(Burst):
    sizes=SIZES[::-1]
