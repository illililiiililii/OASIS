"""Compare bounded PCM reads on two pinned synthetic A009 DLLs."""
from hashlib import sha256
import os
from pathlib import Path
import ssl

from oasis37_pcm import ce, run, test_identity
from oasis40_package import FOLLOW_ROOT


def main():
    if not __debug__:
        raise ValueError('Requires checked workers')
    ce.FORMAT = Path(os.environ['GD13MY_HOME_EXPORTS'])
    frames = [frame for frame, _ in ce.stress_frames(30, 12, motion=True)]
    profiles = (
        ('mixed-worker', '98bca76aa1b525da506285bdd2c168aac682c7228416a88697d1ee4886ca4d04', 4096),
        ('span-worker', '6b9804c3dade2feecf9a780b8ae188f28c86ef51ae42558ec24d6e58c186552e', 7680),
    )
    results = []
    for short in (False, True):
        for worker, pin, limit in profiles:
            with test_identity(Path('C:/Program Files/Git/usr/bin/openssl.exe')) as (cert, key, peer):
                pem = cert.read_bytes()
                digest = sha256(ssl.PEM_cert_to_DER_cert(pem.decode())).hexdigest().encode()
                files = {'i30-aare-ca.pem': pem, 'i30-aare-client.pem': pem,
                         'i30-aare-client-key.pem': key.read_bytes(), 'i30-aare-peer-sha256.txt': digest}
                results.append(run(str(FOLLOW_ROOT / worker), pin, files, peer, frames,
                                   short, limit=limit))
    assert len({pixels for _, pixels in results}) == 1
    assert [sum(counts.values()) for counts, _ in results] == [60, 45, 255, 255]


if __name__ == '__main__':
    main()
