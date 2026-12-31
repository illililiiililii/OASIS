"""One PC64 image, split USB guidance, two independently identified ARM builds."""
from array import array
from hashlib import sha256
from random import Random

from check104_external import ExternalHome,check_focus
from check150_burst import Burst,Waiting,INTERVAL
from check89_guest import ROOT

PREFIX='mtls89renderVoice199'
PROFILES=('Fixed','Packet','TraceFixed','TracePacket','TraceRejoinPacket','TraceSlotsPacket','TraceEightPacket','TraceSixteenPacket','Route205Packet','Cadence206Packet')


def tag_for(profile,n):
    if not __debug__ or profile not in PROFILES or not n.isascii() or not n.isdecimal():
        raise ValueError('isolated guide run and fresh trial number required')
    return PREFIX+profile+'x'+n


def source(tone):
    assert tone[:8]==bytes(8) and len(tone)==648
    # A repeatable, non-periodic component distinguishes a missing tail
    # from an earlier cycle of the same 1200 Hz synthetic guide.
    cycle=array('h',tone[8:])
    random=Random(199)
    x=array('h',(cycle[i%320]+random.randrange(-1900,1901) for i in range(12288)))
    return x.tobytes()


class Prompt(Burst):
    # The 195/196 receiver uses the native transient grant. The old
    # combined-focus fixture must still require its different reply.
    expected_guide=2
    sizes=(2048,)*12

    def __init__(self,ctx):
        Waiting.__init__(self,ctx)
        pcm=source(self.guide)
        self.fingerprint=sha256(pcm).hexdigest()
        self.burst=[bytes(8)+pcm[i:i+2048] for i in range(0,len(pcm),2048)]
        assert len(self.burst)==12 and all(len(q)==2056 for q in self.burst)
        self.count150=0

    def evidence(self):
        return dict(super().evidence(),pilot199=self.fingerprint)


def confirm(summary):
    check_focus(summary,False,2)
    p=summary['external']
    assert p['sent']==12 and tuple(p['payload_bytes'])==Prompt.sizes
    assert p['min_interval_ticks']==INTERVAL
    assert all(b[0]-a[0]>=INTERVAL for a,b in zip(p['prompt'],p['prompt'][1:]))
    assert not summary['pending_at_exit'] and summary['idle_requests']>0
