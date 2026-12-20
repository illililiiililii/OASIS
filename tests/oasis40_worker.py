"""Authenticated ARM worker, mocked WinMM/USB. No stored credentials."""
from pathlib import Path
from hashlib import sha256
import os
import ssl

from oasis32_linked import Mixed
from oasis37_pcm import Music, run, ce, test_identity
from oasis40_package import WORKER, NEW, DRIVER


class GapMusic(Music):
    last_pcm_ms = last_write_ms = None
    idle_blocks = 0

    def waveOutWrite(self, dev, hdr, *args):
        # Preserve every original nonzero sample assertion. Extra writes are
        # legal only on the idle mixed stream, at most once per period.
        if any(self.cpu.mem_read(self.word(hdr), 3840)):
            self.last_pcm_ms = self.last_write_ms = self.ms
            return super().waveOutWrite(dev, hdr, *args)
        assert self.mark is None and self.last_pcm_ms is not None
        assert 20 <= self.ms - self.last_pcm_ms < 400
        assert self.ms - self.last_write_ms >= 20
        self.last_write_ms = self.ms
        self.idle_blocks += 1
        result = Mixed.waveOutWrite(self, dev, hdr, *args)
        assert self.accepted.pop() == bytes(3840)
        return result

    def waveOutClose(self, *args):
        assert self.idle_blocks == 7, self.idle_blocks
        print('idle blocks', self.idle_blocks)
        return super().waveOutClose(*args)


def main():
    if not __debug__:
        raise ValueError("requires assertions")
    ce.FORMAT = Path(os.environ['GD13MY_HOME_EXPORTS'])
    sequence = [f for f, _ in ce.stress_frames(30, 12, motion=True)]
    results = []
    for short in (False, True):
        with test_identity(Path('C:/Program Files/Git/usr/bin/openssl.exe')) as (cert, key, peer):
            pem = cert.read_bytes()
            pin = sha256(ssl.PEM_cert_to_DER_cert(pem.decode())).hexdigest().encode()
            files = {'i30-aare-ca.pem': pem, 'i30-aare-client.pem': pem,
                     'i30-aare-client-key.pem': key.read_bytes(), 'i30-aare-peer-sha256.txt': pin}
            results.append(run(str(WORKER), NEW[DRIVER], files, peer, sequence, short, receiver=GapMusic))
    assert results[0][1] == results[1][1]
    assert [sum(r[0].values()) for r in results] == [60, 255]


if __name__ == '__main__':
    main()
