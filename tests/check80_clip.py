"""Fixed .061 ARM clip79 under a PC TLS receiver. Synthetic input, no device I/O."""
from hashlib import sha256
from pathlib import Path
from time import perf_counter
import json
import sys
import av
from check80_native import Loop, Output, compare, identity, packets, synthetic_h264, wrap
from check80_pending import run
from oasis50_dll import Library

ROOT = Path(__file__).resolve().parents[2]/'Workspace'
DLLS = {
    'prior': ('astra50/prepared', 'a4368089f10f1573046e8ef1a26c09db4cc9b27b942b6e7685948f6d620ab6a0'),
    'clip79': ('astra79/clip', '30d750f2e0813c700d39562d2fe749bcbb3bcca70c77853d7682890190fe9542'),
}


class ArmOutput(Output):
    def __init__(self, name):
        super().__init__()
        folder, pin = DLLS[name]
        file = ROOT/folder/'i30lc50.dll'
        if sha256(file.read_bytes()).hexdigest()!=pin:
            raise ValueError('wrong test PE')
        self.lib = Library(file)
        self.calls = []
        self.opens = 0

    def clear(self, kind):
        if kind=='audio' and self.decoder:
            assert self.lib.stop()==0 and self.lib.call('used')==0
            self.decoder = None

    def push(self, kind, data):
        if kind!='audio':
            return super().push(kind,data)
        if self.decoder is None:
            assert self.lib.start(bytes.fromhex('1190'))==0
            self.opens += 1
            self.decoder = self.lib
        before = perf_counter()
        pcm = self.decoder.decode(data, True)
        self.calls.append(perf_counter()-before)
        self.digest.update(pcm)
        self.counts[kind] += 1

    def detach(self):
        assert self.decoder is None and self.calls
        self.lib.detach()
        assert self.lib.reserved==self.lib.committed==0


def verify(openssl):
    music = [wrap(bytes(p)) for p in packets()]*3
    video = synthetic_h264(av)
    ordinary, rejoin = set(), set()
    with identity(openssl) as creds:
        def factory(test_keys):
            link = Loop(test_keys)
            link.hu.audio = out
            return link
        for first in (False,True):
            for name in DLLS:
                out = ArmOutput(name)
                rejoin.add(run(creds, first, factory=factory))
                assert out.opens==4 and len(out.calls)==9
                out.detach()
        assert len(rejoin)==1
        yield dict(focus_rejoin_pcm=rejoin.pop(), sessions=4, reopens=12)
        for i,rate in enumerate((100,70,50,30,125)):
            for shared in (True,False):
                # Rotate PE order, do not run competing emulators at the same time.
                for name in list(DLLS)[::1 if (i+shared)%2 else -1]:
                    out = ArmOutput(name)
                    row = compare(creds,music,video,rate,shared,factory=factory)
                    assert out.opens==1 and len(out.calls)==len(music)
                    ordinary.add(row['pcm'])
                    assert len(ordinary)==1
                    out.detach()
                    yield dict(row,dll=name,mean_ms=round(sum(out.calls)*1000/len(out.calls),3),
                               peak=out.lib.peak,commit_peak=out.lib.high,final=out.lib.committed)


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=2:
        raise ValueError('run with assertions and OpenSSL path')
    for sample in verify(Path(sys.argv[1])):
        print(json.dumps(sample),flush=True)
