"""A007 linked ARM, real TLS records, synthetic peer and modeled WaveOut."""
from collections import deque
from hashlib import sha256
from pathlib import Path
import argparse
import json
import os
import ssl
import struct
from oasis32_linked import Mixed, ce, test_identity, Bench


class Continuous(Mixed):
    def plan(self, cycles, gap80):
        self.durations=(20,80,40) if gap80 else (20,40,80)
        self.slot_count=4
        self.user_exit=True
        self.cycles=cycles
        self.pairs=0
        self.samples=deque()
        self.blocks=0
        self.owner_timeout_us=3_600_000_000
        self.pair()

    def pair(self):
        n=self.durations[self.pairs % 3]//20
        amp=16000+4*(self.pairs%700)
        note=4096+self.pairs%100
        self.music=struct.pack('<hh',amp,-amp)*(960*n)
        self.guide=struct.pack('<h',note)*(320*n)
        previous=getattr(self,'last_note',note)
        self.last_note=note
        def stereo(x):
            return struct.pack('<hh',x+amp//4,x-amp//4)
        mixed=stereo(note)*960
        self.samples.append(stereo((previous*2+note)//3)+stereo((previous+note*2)//3)+mixed[8:])
        self.samples.extend([mixed]*(n-1))
        self.pairs+=1
        if self.pairs%300==0:
            print(json.dumps(dict(pairs=self.pairs,drained=self.blocks)),flush=True)

    def waveOutWrite(self,*args):
        result=super().waveOutWrite(*args)
        actual=self.accepted.pop()
        expected=self.samples.popleft()
        if actual!=expected:
            error=next(i for i,(a,b) in enumerate(zip(actual,expected)) if a!=b)
            raise AssertionError((self.pairs,self.blocks,error,actual[:4],expected[:4]))
        self.blocks+=1
        return result

    def send_video(self,index):
        if index==8:
            # Hold frame 9 after the touch timeout fixture until the peer has credits for every PCM pair.
            self.next_pair()
            return
        if index==9:
            # STOP is destructive. Send after the last accepted 20ms tail,
            # not on the earlier channel credit for a queued packet.
            assert not self.samples
            self.music=struct.pack('<hh',16000,-16000)*960
            self.samples.append(self.music)
            self.service_frame(bytes([128,2]),6)
            self.service_frame(bytes(10)+self.music,4)
        Bench.send_video(self,index)

    def next_pair(self):
        self.ms+=self.durations[(self.pairs-1)%3]
        if self.pairs==3*self.cycles:
            Bench.send_video(self,8)
        else:
            self.pair()
            self.service_frame(bytes(10)+self.music,4)
            self.service_frame(bytes(10)+self.guide,6)

    def dispatch_secure(self,channel,flags,message):
        if channel in (4,6) and message[:2]==bytes([128,4]) and self.started_video and len(self.credits)<6*self.cycles:
            assert message==bytes([128,4,8,channel+6,16,1])
            self.credits.append(channel)
            if len(self.credits)%2==0:
                assert sorted(self.credits[-2:])==[4,6]
                self.next_pair()
            return
        super().dispatch_secure(channel,flags,message)


def run(cycles, revised=False, gap80=False, burst=False):
    from oasis35_package import DLL, PIN
    if burst:
        DLL=DLL.parent.parent/'burst39-worker/i30usb.dll'
        PIN='c5aecaf4c4cb93513859a905728bdc09abd64aa456376825cd1c0c5070f47a78'
    elif revised:
        DLL=DLL.parent.parent/'pair36-worker/i30usb.dll'
        PIN='43271b1d2fb84060afcba0fa93faf64b65f64c21a09b5a2a3dfc4ef1b0b5df6a'
    if not __debug__ or cycles<1 or sha256(DLL.read_bytes()).hexdigest()!=PIN:
        raise ValueError('use a verified A007 DLL and enable assertions')
    ce.FORMAT=Path(os.environ['GD13MY_HOME_EXPORTS'])
    frames=[f for f,_ in ce.stress_frames(30,12,motion=True)]
    with test_identity(Path('C:/Program Files/Git/usr/bin/openssl.exe')) as (cert,key,peer):
        pem=cert.read_bytes()
        pin=sha256(ssl.PEM_cert_to_DER_cert(pem.decode())).hexdigest().encode()
        files={'i30-aare-ca.pem':pem,'i30-aare-client.pem':pem,
               'i30-aare-client-key.pem':key.read_bytes(),'i30-aare-peer-sha256.txt':pin+b'\r\n'}
        g=Continuous(DLL,files,peer,frames,False,False)
        g.plan(cycles, gap80)
        g.attach()
        assert g.authenticated and g.replied and g.retired, (g.debug[-8:],g.pairs,g.blocks,len(g.credits),g.started_video)
        assert g.video_acks==g.projected==len(frames)
        assert [e[:3] for e in g.touch_reports]==list(g.gesture)
        assert not g.wave_opened and not g.wave_slots and not g.allocations and not any(g.stack)
        assert all(h[2] for h in g.handles.values())
        assert g.blocks==cycles*7+1 and not g.samples
        assert len(g.credits)==cycles*6+1 and g.credits[-1]==4
        print(json.dumps(dict(dll=PIN,mode='audio between video frames 8 and 9, mock wave',
                              pairs=g.pairs,pattern=g.durations,credits=len(g.credits),pcm_ms=20*g.blocks,
                              wave_blocks=g.blocks,arm_peak_alloc=g.peak_bytes,
                              frames=g.projected,goodbye=g.replied)))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cycles',type=int)
    revision=p.add_mutually_exclusive_group()
    revision.add_argument('--revised', action='store_true')
    revision.add_argument('--burst', action='store_true')
    p.add_argument('--gap80',action='store_true',help='80 ms rather than 40 ms on first overdue block')
    args=p.parse_args()
    run(args.cycles,args.revised,args.gap80,args.burst)
