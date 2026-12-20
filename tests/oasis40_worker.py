"""Authenticated ARM worker, mocked WinMM/USB. No stored credentials."""
from pathlib import Path
from hashlib import sha256
import os
import ssl

from oasis37_pcm import run, ce, test_identity
from oasis40_package import WORKER, NEW, DRIVER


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
            results.append(run(str(WORKER), NEW[DRIVER], files, peer, sequence, short))
    assert results[0][1] == results[1][1]
    assert [sum(r[0].values()) for r in results] == [60, 255]


if __name__ == '__main__':
    main()
