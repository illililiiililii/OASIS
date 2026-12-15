"""OASIS scalar AA ARM experiment. Use distinct workspace-only builds."""
from verify_ff10 import (WORK, ce, reference, run, test_identity, Path, os, sha256, ssl)
from verify_ff13_damage import damaged
from verify_ff10 import BASE, Native, Surface, DD, scalar
import build_ff10
import sys

class DenyGrowth(Native):
    denied = 0

    def HeapAlloc(self, heap, flags, size, *_):
        if size == 65536 + 64:
            self.denied += 1
            return 0
        return super().HeapAlloc(heap, flags, size)


def fail_growth(folder, peer, files, frames, refs):
    seq = frames.copy()
    seq[2] = b'\0\0\0\1\x0c' + b'\xff'*33000 + b'\x80' + seq[2]
    guest = DenyGrowth(folder/'i30usb.dll', files, peer, seq, False, False)
    guest.mode, guest.hashes, guest.cpu_frames = 'planar', [], []
    guest.overlay = Surface(DD, folder)
    scalar(guest.overlay.t.cpu)
    guest.on_frame = guest.finish_frame
    guest.mount()
    guest.attach()
    assert guest.run(guest.entry, (BASE, 0, 0)) == 1
    assert guest.denied == 1 and guest.authenticated
    assert guest.video_acks == guest.projected == 2
    assert guest.hashes == [x[0] for x in refs[:2]]
    assert guest.overlay.hashes == [x[1] for x in refs[:2]]
    assert not (guest.loaded or guest.task or guest.allocations or guest.overlay.t.objects)
    assert guest.ff10_guard and guest.word(guest.ff10_guard) == 0
    assert 'FF10: closed' in guest.debug and 'FF10: first fallback' not in guest.debug


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    root = WORK / 'oasis17'
    if sys.argv[1:] == ['build']:
        for variant in ('fixed19', 'small19'):
            build_ff10.OUT = root / variant
            build_ff10.compile_test('planar', small_au=variant == 'small19')
        sys.exit(0)
    ce.FORMAT = Path(os.environ['GD13MY_HOME_EXPORTS'])
    frames = [p for p, _ in ce.stress_frames(30, 12, motion=True)]
    refs = reference(frames)
    print('stream', sha256(b''.join(frames)).hexdigest(), list(map(len, frames)), flush=True)
    with test_identity(Path('C:/Program Files/Git/mingw64/bin/openssl.exe')) as (cert, key, peer):
        pem = cert.read_bytes()
        pin = sha256(ssl.PEM_cert_to_DER_cert(pem.decode())).hexdigest().encode()
        files = {'i30-aare.opt': b'1\n', 'i30-aare-ca.pem': pem, 'i30-aare-client.pem': pem,
                 'i30-aare-client-key.pem': key.read_bytes(), 'i30-aare-peer-sha256.txt': pin+b'\r\n',
                 'i30-aa-accel.opt': b'D'}
        for case in sys.argv[1:] or ('planar', 'split', 'grow', 'bad-first', 'damage', 'oom'):
            if case == 'oom':
                fail_growth(root/'small19/planar/isolated-field-diagnostic-batch', peer, files, frames, refs)
                print('oom OK')
                continue
            checks = []
            for variant in ('fixed19', 'small19'):
                folder = root / variant / 'planar/isolated-field-diagnostic-batch'
                if case == 'damage':
                    damaged('planar', folder, peer, files, frames, refs)
                    continue
                data = frames.copy()
                mode = case
                if case == 'grow':
                    # Valid filler NAL preceding IDR after two separate parameter sets.
                    pos = data[0].index(b'\0\0\1', 39)
                    assert data[0][pos+3] & 31 == 5
                    data[0] = data[0][:pos] + b'\0\0\0\1\x0c' + b'\xff'*33000 + b'\x80' + data[0][pos:]
                    mode = 'split'
                checks.append(run(folder, mode, peer, files, data, refs))
            assert not checks or checks[0] == checks[1]
            print(case, 'OK', flush=True)
