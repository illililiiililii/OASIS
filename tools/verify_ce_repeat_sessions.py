"""Repeat authenticated ARM sessions, checking per-frame ownership and final resource balance."""
from argparse import ArgumentParser
from pathlib import Path
from hashlib import sha256
from time import monotonic
import json

from measure_ce_pipeline import ce, measure, test_identity


def main():
    ap = ArgumentParser(description=__doc__)
    ap.add_argument('build', type=Path)
    ap.add_argument('--rom-exports', type=Path, required=True)
    ap.add_argument('--openssl', type=Path, required=True)
    ap.add_argument('--sessions', type=int, default=6)
    ap.add_argument('--cycles', type=int, default=20)
    args = ap.parse_args()
    if not __debug__ or args.sessions < 2 or args.cycles < 1:
        ap.error('Use assertions and at least two sessions with positive cycle count')
    ce.FORMAT = args.rom_exports
    frames = [p for p, _ in ce.stress_frames(30, 12, motion=True)] * args.cycles
    seen = {}
    start = monotonic()
    with test_identity(args.openssl) as (cert, key, peer):
        pem = cert.read_bytes()
        import ssl
        pin = sha256(ssl.PEM_cert_to_DER_cert(pem.decode())).hexdigest().encode()
        files = {'i30-aare.opt': b'1\n', 'i30-aare-ca.pem': pem, 'i30-aare-client.pem': pem,
                 'i30-aare-client-key.pem': key.read_bytes(), 'i30-aare-peer-sha256.txt': pin + b'\r\n'}
        for index in range(args.sessions):
            fragment = index % 2 == 1
            run = measure(args.build / 'i30usb.dll', files, peer, frames, False, fragment, False, True, True)
            record = {k: run[k] for k in ('dll', 'worker', 'frames', 'pixels', 'peak', 'touches',
                                          'capture_queries', 'playback_queries', 'short_reads')}
            assert seen.setdefault(fragment, record) == record
            assert len({r['pixels'] for r in seen.values()}) == 1
            print(json.dumps(dict(session=index + 1, elapsed_s=round(monotonic() - start, 2), **record)), flush=True)


if __name__ == '__main__':
    main()
