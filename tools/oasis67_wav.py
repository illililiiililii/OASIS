"""Local audition only. Accept one canonical PCM WAV, never load an arbitrary codec."""

import struct
import sys
import wave
from pathlib import Path

HEADER = struct.Struct("<4sI4s4sIHHIIHH4sI")
MAX_FRAMES = 28800


def prepare(path, percent=25):
    if percent not in (25, 50, 75, 100):
        raise ValueError("volume")
    if not path.is_file():
        raise ValueError("file required")
    with path.open("rb") as src:
        raw = src.read(HEADER.size + 4 * MAX_FRAMES + 1)
    if len(raw) < HEADER.size:
        raise ValueError("missing header")
    riff, size, kind, fmt, n, codec, channels, rate, bps, align, bits, data, length = (
        HEADER.unpack_from(raw)
    )
    if (riff, size, kind, fmt, n, codec, rate, bits, data, length) != (
        b"RIFF",
        len(raw) - 8,
        b"WAVE",
        b"fmt ",
        16,
        1,
        48000,
        16,
        b"data",
        len(raw) - HEADER.size,
    ):
        raise ValueError("canonical 48 kHz PCM16 WAV required")
    if channels not in (1, 2) or align != channels * 2 or bps != rate * align:
        raise ValueError("invalid frame layout")
    if not 1 <= length <= MAX_FRAMES * align or length % align:
        raise ValueError("expected 1 to 28800 complete frames")
    samples = struct.unpack_from(f"<{length // 2}h", raw, HEADER.size)
    peak = max(map(abs, samples))
    if not peak:
        raise ValueError("silent input")
    # Attenuate hot samples, never normalize quiet recordings upward.
    scale = percent / 100 * min(1, 6000 / peak)
    pcm = bytearray(4 * MAX_FRAMES)
    for i in range(length // align):
        struct.pack_into(
            "<hh",
            pcm,
            i * 4,
            round(samples[i * channels] * scale),
            round(samples[i * channels + channels - 1] * scale),
        )
    return pcm


def preview(path, out, percent=25):
    pcm = prepare(path, percent)
    with out.open("xb") as stream, wave.open(stream, "wb") as target:
        target.setparams((2, 2, 48000, MAX_FRAMES, "NONE", ""))
        target.writeframes(pcm)
    with wave.open(str(out), "rb") as check:
        if check.readframes(MAX_FRAMES) != pcm:
            raise ValueError("preview readback")


if __name__ == "__main__":
    preview(
        Path(sys.argv[1]),
        Path(sys.argv[2]),
        int(sys.argv[3]) if len(sys.argv) == 4 else 25,
    )
