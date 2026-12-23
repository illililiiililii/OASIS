"""Prepare reviewed recordings for PC audition, never CE deployment."""

import sys
import wave
from array import array
from hashlib import sha256
from pathlib import Path

RATE = 48000
PEAK = round(32768 * 10 ** (-5 / 20))
NAMES = [
    f"{brand}-{take}-{mode}"
    for brand in ("hyundai", "genesis")
    for take in (1, 2, 3)
    for mode in ("welcome", "goodbye")
]


def pcm(path):
    if path.stat().st_size > 4 * 4 * RATE + 65536:
        raise ValueError("oversize")
    with wave.open(str(path), "rb") as f:
        n = f.getnframes()
        channels = f.getnchannels()
        if (
            channels not in (1, 2)
            or f.getframerate() != RATE
            or f.getsampwidth() != 2
            or f.getcomptype() != "NONE"
            or not 3 * RATE <= n <= 4 * RATE
        ):
            raise ValueError("expected 3-4 s PCM16 mono or stereo at 48 kHz")
        raw = f.readframes(n + 1)
        if len(raw) != 2 * channels * n:
            raise ValueError("partial frame")
    samples = array("h", raw)
    if sys.byteorder != "little":
        samples.byteswap()
    peak = max(map(abs, samples))
    if peak < 64:
        raise ValueError("silent or near silent")
    out = array("h")
    for sample in samples:
        level = round(sample * PEAK / peak)
        out.append(level)
        if channels == 1:
            out.append(level)
    if sys.byteorder != "little":
        out.byteswap()
    return out.tobytes()


def save(path, data):
    with path.open("xb") as stream, wave.open(stream, "wb") as f:
        f.setparams((2, 2, RATE, 0, "NONE", "not compressed"))
        f.writeframes(data)
    with wave.open(str(path), "rb") as f:
        if f.readframes(f.getnframes()) != data:
            raise ValueError("readback")


def render(source, target):
    target.mkdir(exist_ok=False)
    parts = []
    seen = set()
    for name in NAMES:
        data = pcm(source / (name + ".wav"))
        digest = sha256(data).digest()
        if digest in seen:
            raise ValueError("duplicate " + name)
        seen.add(digest)
        save(target / (name + ".wav"), data)
        parts.append(data)
    save(target / "listen.wav", bytes(RATE * 2).join(parts))


if __name__ == "__main__":
    render(Path(sys.argv[1]), Path(sys.argv[2]))
