"""A007 private DLL A/B. Authenticated synthetic peer and in-memory WinMM."""
from hashlib import sha256
from pathlib import Path
import argparse
import json
import os
import ssl
import struct

from oasis36_continuous import Continuous, Bench, test_identity, ce
from oasis35_package import ROOT

BEFORE = 'c5aecaf4c4cb93513859a905728bdc09abd64aa456376825cd1c0c5070f47a78'
AFTER = 'c740742efe879d1622d3f38f94c47d41ec7c7ee31fb607d951528d1021be06e1'


COMBINED = 'c9d9ec905cb97c65f2aedf0867f1c976c44cd0e0a5517e59e6c40cb074368bda'


class Music(Continuous):
    packets = 0
    mark = None

    def more(self):
        # 15 * 8192 = 32 * 3840 exactly. Distinct stereo pairs across boundaries.
        i = self.packets + 1
        payload = struct.pack('<hh', 1000*i, -1500*i) * 2048
        self.service_frame(bytes(10) + payload, 4)
        self.packets = i

    def send_video(self, index):
        if index != 9:
            return super().send_video(index)
        assert not self.samples
        music = b''.join(struct.pack('<hh',1000*i,-1500*i)*2048 for i in range(1,16))
        self.samples.extend(music[i:i+3840] for i in range(0,len(music),3840))
        self.service_frame(bytes([128,2]), 6)
        self.mark = self.video_reads.copy()
        self.more()
        self.more()

    def dispatch_secure(self, channel, flags, message):
        if self.mark is not None and channel == 4 and message[:2] == bytes([128,4]):
            assert message == bytes([128,4,8,10,16,1])
            self.credits.append(channel)
            if self.packets < 15:
                self.more()
            self.ms += 43
            return
        super().dispatch_secure(channel,flags,message)

    def waveOutWrite(self,*args):
        result = super().waveOutWrite(*args)
        if self.mark is not None and not self.samples:
            self.counts = self.video_reads - self.mark
            self.mark = None
            Bench.send_video(self,9)
        return result


def run(dirname,pin,files,peer,frames,fragment, *, receiver=Music, limit=4096):
    dll = ROOT/dirname/'i30usb.dll'
    if not __debug__ or sha256(dll.read_bytes()).hexdigest() != pin:
        raise ValueError('check worker binary and assertions')
    g = receiver(dll,files,peer,frames,False,False)
    if limit == 7680:
        profile = json.loads((dll.parent / 'abi.json').read_bytes())['i30usb.dll']
        assert profile['pcm_read_limit'] == limit and profile['sha256'] == pin
        g.max_read = limit
    else:
        assert limit == 4096
    g.plan(2, True)
    g.fragment = fragment
    g.attach()
    assert g.authenticated and g.replied and g.retired
    assert g.video_acks == g.projected == len(frames)
    assert [e[:3] for e in g.touch_reports] == list(g.gesture)
    assert not g.wave_opened and not g.wave_slots and not g.allocations and not any(g.stack)
    assert all(h[2] for h in g.handles.values())
    assert g.packets == 15 and g.blocks == 46 and not g.samples
    assert g.credits[12:] == [4]*15 and g.credits[:12].count(6) == 6
    assert bool(g.short_reads) == fragment
    assert g.pixels.hexdigest() != sha256().hexdigest()
    if pin == BEFORE:
        assert set(g.video_reads) == {512}
    else:
        assert g.counts[limit] and g.max_read == limit
    print(json.dumps(dict(worker=dirname,short=g.short_reads,music_reads=g.counts,
                          total=sum(g.video_reads.values()),peak=g.peak_bytes,blocks=g.blocks,
                          frames=g.projected,goodbye=g.replied)), flush=True)
    return g.counts, g.pixels.hexdigest()


if __name__ == '__main__':
    ce.FORMAT = Path(os.environ['GD13MY_HOME_EXPORTS'])
    sequence = [f for f,_ in ce.stress_frames(30,12,motion=True)]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--combined', action='store_true', help='Latest peer expiry + music-only build')
    args = parser.parse_args()
    builds = [('pcm43-worker', COMBINED, False), ('pcm43-worker', COMBINED, True)] if args.combined else [
        ('burst39-worker', BEFORE, False), ('pcm41-worker', AFTER, False), ('pcm41-worker', AFTER, True)]
    results = []
    for name,pin,fragment in builds:
        with test_identity(Path('C:/Program Files/Git/usr/bin/openssl.exe')) as (cert,key,peer):
            pem = cert.read_bytes()
            fingerprint = sha256(ssl.PEM_cert_to_DER_cert(pem.decode())).hexdigest().encode()
            files = {'i30-aare-ca.pem':pem, 'i30-aare-client.pem':pem,
                     'i30-aare-client-key.pem':key.read_bytes(),'i30-aare-peer-sha256.txt':fingerprint+b'\r\n'}
            results.append(run(name,pin,files,peer,sequence,fragment))
    assert len({r[1] for r in results}) == 1
    expected = [60, 255] if args.combined else [255, 60, 255]
    assert [sum(r[0].values()) for r in results] == expected
