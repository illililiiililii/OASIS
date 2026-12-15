"""OASIS scalar AA ARM experiment. Use distinct workspace-only builds."""
from verify_ff10 import (WORK, ce, reference, run, test_identity, Path, os, sha256, ssl)
from verify_ff13_damage import damaged
import build_ff10
import sys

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
        for case in sys.argv[1:] or ('planar', 'split', 'grow', 'bad-first', 'damage'):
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
