"""OASIS 69. Original short scores for offline FluidSynth audition. No CE changes."""

import subprocess
import sys
import wave
from array import array
from hashlib import sha256
from pathlib import Path
from struct import pack

from oasis68_listen import NAMES, render, save

BANK = "9575028c7a1f589f5770fccc8cff2734566af40cd26ed836944e9a5152688cfe"

# Two phrases per take. Onsets in milliseconds, MIDI pitch and key velocity.
# Each harmonic bed: entrance, cello root, open piano/harp voicing.
SCORES = [
    (
        3830,
        [(0, 43, [50, 59, 62]), (1100, 36, [48, 55, 64, 71])],
        [(90, 62, 64), (520, 67, 61), (855, 69, 53), (1160, 71, 60), (1640, 76, 69)],
    ),
    (
        3910,
        [(0, 40, [52, 59, 67]), (1060, 36, [48, 55, 64]), (1650, 43, [50, 59, 62])],
        [(75, 76, 56), (520, 74, 55), (825, 71, 58), (1115, 69, 54), (1700, 67, 62)],
    ),
    (
        3730,
        [(0, 38, [50, 57, 61, 66]), (1220, 45, [52, 59, 64])],
        [(75, 61, 60), (360, 64, 51), (740, 66, 64), (1245, 71, 62), (1620, 73, 54)],
    ),
    (
        3970,
        [(0, 45, [52, 61, 64]), (740, 42, [49, 57, 61]), (1490, 38, [50, 57, 66])],
        [(80, 73, 58), (470, 69, 52), (780, 68, 57), (1130, 64, 47), (1550, 62, 61)],
    ),
    (
        3930,
        [(0, 41, [48, 57, 64]), (925, 43, [50, 59, 65]), (1540, 36, [48, 55, 64])],
        [(80, 60, 67), (555, 65, 58), (965, 67, 60), (1240, 71, 51), (1605, 72, 69)],
    ),
    (
        3890,
        [(0, 43, [50, 59, 62]), (885, 45, [52, 60, 64]), (1500, 41, [48, 57, 64])],
        [(85, 74, 58), (605, 71, 57), (936, 69, 55), (1180, 67, 50), (1550, 65, 58)],
    ),
    (
        3990,
        [(0, 34, [46, 53, 62, 69]), (1120, 41, [48, 57, 64])],
        [(155, 57, 62), (645, 62, 59), (1040, 65, 60), (1445, 67, 50), (1810, 69, 62)],
    ),
    (
        3980,
        [(0, 41, [48, 57, 64]), (1070, 38, [45, 53, 60]), (1715, 34, [46, 53, 62])],
        [(125, 69, 58), (675, 65, 54), (1120, 64, 53), (1490, 62, 48), (1780, 58, 63)],
    ),
    (
        3850,
        [(0, 37, [49, 56, 65]), (900, 41, [48, 56, 63]), (1520, 32, [44, 51, 60, 67])],
        [(100, 60, 61), (435, 65, 56), (980, 68, 61), (1310, 70, 49), (1580, 72, 58)],
    ),
    (
        3950,
        [(0, 44, [51, 60, 67]), (1110, 37, [49, 56, 65])],
        [(125, 72, 57), (550, 68, 55), (870, 67, 54), (1170, 65, 54), (1720, 61, 60)],
    ),
    (
        3980,
        [(0, 35, [47, 54, 62, 69]), (960, 40, [47, 55, 62]), (1575, 38, [50, 57, 66])],
        [(135, 59, 60), (540, 62, 59), (1010, 67, 62), (1350, 69, 52), (1730, 74, 60)],
    ),
    (
        3990,
        [(0, 38, [50, 57, 66]), (880, 43, [50, 59, 66]), (1680, 38, [45, 54, 62, 64])],
        [(120, 74, 55), (660, 69, 49), (940, 67, 55), (1390, 66, 50), (1770, 62, 63)],
    ),
]


def vlq(n):
    data = [n & 127]
    while n > 127:
        n >>= 7
        data.insert(0, (n & 127) | 128)
    return bytes(data)


def midi(i):
    duration, beds, melody = SCORES[i]
    dark = i >= 6
    events = []

    def emit(t, *msg):
        events.append((t, bytes(msg)))

    def note(c, t, key, v, hold):
        emit(t, 144 + c, key, v)
        emit(t + hold, 128 + c, key, 40)

    # 500 PPQN, 120 BPM gives 1 ms/tick. Musical phrasing is rubato.
    emit(0, 255, 81, 3, 7, 161, 32)
    for ch, (program, pan, gain, room) in enumerate(
        (
            (0, 63, 107, 49),
            (42, 52, 76 if dark else 62, 40),
            (46, 80, 90, 61),
            (0, 59, 84, 49),
        )
    ):
        emit(0, 192 + ch, program)
        for cc, value in [(7, gain), (10, pan), (91, room), (93, 0)]:
            emit(0, 176 + ch, cc, value)
    for n, (t, bass, keys) in enumerate(beds):
        end = beds[n + 1][0] if n + 1 < len(beds) else 2470
        note(1, t + 15, bass, 54 if dark else 43, end - t - 42)
        for j, k in enumerate(keys):
            note(3, t + 32 + j * 27, k, 42 - j * 2, end - t - 33 - j * 27)
        arp = keys if not i % 2 else keys[::-1]
        for j, k in enumerate(arp):
            note(
                2,
                t + 55 + j * (115 if i // 2 in (1, 4) else 76),
                k + 12,
                41 - j * 2,
                710,
            )
    for j, (t, key, v) in enumerate(melody):
        hold = (melody[j + 1][0] - t + 65) if j + 1 < len(melody) else 1050
        lead = 2 if i // 2 in (1, 4) else 0
        note(lead, t, key, v, hold)
        if j == len(melody) - 1 or (j == 0 and dark):
            note(2 if lead == 0 else 0, t + 37, key + 12 if key < 66 else key, 42, 910)
    track = bytearray()
    prev = 0
    for t, msg in sorted(events, key=lambda item: item[0]):
        track += vlq(t - prev) + msg
        prev = t
    track += vlq(duration - prev) + bytes([255, 47, 0])
    return (
        b"MThd" + pack(">IHHH", 6, 0, 1, 500) + b"MTrk" + pack(">I", len(track)) + track
    )


def main(root):
    if sys.byteorder != "little":
        raise ValueError("little endian PCM required")
    (exe,) = root.glob("fs/*/bin/fluidsynth.exe")
    bank = root / "gs.sf2"
    raw = bank.read_bytes()
    if sha256(raw).hexdigest() != BANK:
        raise ValueError("unexpected instrument bank")
    src = root / "source"
    src.mkdir()
    for i, name in enumerate(NAMES):
        path = root / (name + ".mid")
        path.write_bytes(midi(i))
        out = root / (name + ".wav")
        subprocess.run(
            [
                str(exe),
                "-ni",
                "-F",
                str(out),
                "-T",
                "wav",
                "-O",
                "s16",
                "-r",
                "48000",
                "-g",
                "0.42",
                "-C",
                "0",
                "-o",
                "synth.reverb.room-size=0.76",
                "-o",
                "synth.reverb.damp=0.55",
                "-o",
                "synth.reverb.level=0.48",
                str(bank),
                str(path),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        size = SCORES[i][0] * 48
        with wave.open(str(out), "rb") as f:
            a = array("h", f.readframes(size))
        if len(a) != size * 2 or max(map(abs, a)) >= 32767:
            raise ValueError(name)
        # 590 ms cosine-shaped tail to prevent clicks at the clip boundary.
        from math import cos, pi

        fade = 590 * 48
        for k in range(fade):
            gain = 0.5 - 0.5 * cos(pi * k / fade)
            for c in (1, 2):
                a[-2 * k - c] = round(a[-2 * k - c] * gain)
        save(src / (name + ".wav"), a.tobytes())
        print(name, flush=True)
    render(src, root / "audition")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
