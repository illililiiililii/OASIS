"""Offline .061 preview. Only reviewed, exact WAV files may enter this image."""

import sys
from array import array
from hashlib import sha256
from pathlib import Path

from oasis67_wav import HEADER

ROOT = Path(__file__).resolve().parents[2] / "Workspace/astra69/pairs90"
FILES = (
    (
        "hyundai-3-welcome.wav",
        "91ccbe7f80ef83682f6cd1ad8f953db881e84ef5828ad8ea351840a45d183839",
    ),
    (
        "hyundai-3-goodbye.wav",
        "39019a9f76a27f311fdfbd590f034ed3c948efb66312e6ef7f70834625ac3a60",
    ),
    (
        "genesis-2-welcome.wav",
        "a0e179ea770fc176ba7a9617e889c935c048048f1eb44ef17e403b5b52712a41",
    ),
    (
        "genesis-2-goodbye.wav",
        "a63e87b065085a2fee84d8d41f165526cc7da6334f3b52176a50e5782aa944d7",
    ),
)


def bank(root=ROOT):
    data = bytearray()
    for name, digest in FILES:
        path = root / name
        if sys.byteorder != "little" or path.stat().st_size != 768044:
            raise ValueError("expected 4s stereo PCM16")
        raw = path.read_bytes()
        if sha256(raw).hexdigest() != digest or HEADER.unpack_from(raw) != (
            b"RIFF",
            768036,
            b"WAVE",
            b"fmt ",
            16,
            1,
            2,
            48000,
            192000,
            4,
            16,
            b"data",
            768000,
        ):
            raise ValueError("unverified preview")
        samples = array("h", raw[44:])
        summed = [a + b for a, b in zip(samples[::2], samples[1::2], strict=True)]
        peak = max(map(abs, summed))
        if not peak:
            raise ValueError("silent preview")
        data.extend(array("h", (round(v * 6000 / peak) for v in summed)).tobytes())
    return bytes(data)
