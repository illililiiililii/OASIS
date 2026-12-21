"""Fail commitments after codec open while the decoder requests reference pictures."""
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory
import av
from oasis48_pipeline import Current,BASE,DEPS,run


def gop():
    codec=av.CodecContext.create('libx264','w')
    codec.width,codec.height,codec.pix_fmt=800,480,'yuv420p'
    codec.time_base=Fraction(1,30)
    codec.bit_rate=1500000
    codec.options={'preset':'ultrafast','tune':'zerolatency','profile':'baseline',
                   'x264-params':'keyint=6:min-keyint=6:scenecut=0:bframes=0:ref=1:threads=1:repeat-headers=1'}
    graph=av.filter.Graph()
    source=graph.add('testsrc2','size=800x480:rate=30')
    sink=graph.add('buffersink')
    source.link_to(sink)
    graph.configure()
    out=[]
    for i in range(12):
        frame=sink.pull()
        frame.pict_type=0
        packet,=codec.encode(frame)
        assert packet.is_keyframe==(i%6==0)
        out.append(bytes(packet))
    return out


class Short(Current):
    refused=0

    def VirtualAlloc(self,addr,n,kind,prot,*args):
        if kind==4096 and self.committed+n>self.limit:
            self.refused+=1
            print('declined',self.video_acks,self.committed,n,flush=True)
            return 0
        return super().VirtualAlloc(addr,n,kind,prot,*args)


def trial(dll,creds,ctx,frames):
    predictive=gop()
    original=None
    reference=None
    for stream,limit in [(frames,1048576),(frames,3145728),(predictive,4194304),
                         (predictive,1048576),(predictive,3145728)]:
        g=Short(dll,creds,ctx,stream.copy(),False,False)
        g.limit=limit
        g.mode,g.user_exit,g.slot_count='short',True,4
        g.checks,g.ack_ms=[],[]
        g.music,g.guide=b'\x20\x4e\xe0\xb1'*960,b'\x70\x17'*320
        g.mount()
        try:
            g.attach()
        finally:
            print('pressure',limit,g.projected,g.video_acks,g.refused,g.replied,g.retired,
                  g.high,len(g.allocations),g.loaded,[s for s in g.debug if 'O47' in s or 'O48' in s],flush=True)
        assert g.run(g.entry,(BASE,0,0))==1
        print('crc',g.checks,flush=True)
        assert not g.reserved and not g.allocations and not g.loaded
        assert g.authenticated and g.replied and g.retired and g.video_acks==12
        assert g.accepted[0]==b'\xf8\x2a\xe8\x03'*960
        assert [e[:3] for e in g.touch_reports]==list(g.gesture)
        refused=limit<4194304
        assert bool(g.refused)==refused
        assert sum('O48 scalar memory fallback' in s for s in g.debug)==int(refused)
        if stream is frames:
            if original is None:original=g.checks
            assert g.projected==12 and g.checks==original
        elif limit==4194304:
            assert g.projected==12
            reference=g.checks
        elif limit==1048576:
            assert g.checks==reference
        else:
            assert g.projected==7 and g.checks==reference[:1]+reference[6:]
            assert any('IDR restored' in s for s in g.debug)


if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    with TemporaryDirectory(prefix='pressure48-') as tmp:
        run(Path(tmp),DEPS,True,candidate=trial,dev48=True)
