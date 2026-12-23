"""OASIS 69 user grid. Offline MIDI and WAV audition only."""

import subprocess
import sys
import wave
from array import array
from hashlib import sha256
from math import pi, sin
from pathlib import Path
from struct import pack
from zipfile import ZIP_DEFLATED, ZipFile

from oasis68_listen import NAMES, PEAK, RATE, pcm, save
from oasis69_score import BANK, vlq

# Six notes then two separated dyads. Half-beat grid at 93 BPM.
UP = (57, 62, 65, 71, 72, 77, (57, 65), (62, 71))
DOWN = (77, 72, 71, 65, 62, 57, (62, 71), (55, 59))
GRID = (0, 1, 2, 3, 4, 5, 7, 9)
PPQ = 960
TEMPO = round(60_000_000 / 93)
# Transposition, lead channel per onset, dynamics, welcome and farewell
# foundation (grid time, cello note, soft piano voicing).
TAKES = [
    (
        0,
        "00000000",
        (62, 64, 66, 59, 65, 72, 55, 58),
        [(0, 38, [50, 53]), (4, 41, [48, 57]), (7, 38, [50]), (9, 43, [50, 55])],
        [(0, 41, [48, 57]), (2, 43, [50, 55]), (3, 38, [50, 57]), (7, 43, [50, 55])],
    ),
    (
        2,
        "22200022",
        (69, 67, 73, 62, 67, 68, 65, 62),
        [
            (0, 38, [45, 53]),
            (3, 43, [50, 59]),
            (4, 41, [48, 55]),
            (7, 38, [45, 53]),
            (9, 43, [47, 57]),
        ],
        [(0, 38, [45, 53]), (2, 43, [50, 55]), (3, 41, [48, 57]), (7, 43, [47, 50])],
    ),
    (
        -2,
        "00022200",
        (66, 60, 65, 70, 72, 77, 60, 57),
        [
            (0, 41, [48, 55]),
            (3, 40, [47, 55]),
            (4, 38, [45, 53, 60]),
            (7, 41, [48, 55]),
            (9, 43, [50, 57]),
        ],
        [
            (0, 38, [45, 53, 60]),
            (2, 40, [47, 55]),
            (3, 41, [48, 57]),
            (7, 43, [50, 57]),
            (9, 36, [48, 52]),
        ],
    ),
    (
        -5,
        "00000000",
        (56, 61, 65, 62, 58, 69, 58, 54),
        [
            (0, 38, [45, 50, 53]),
            (3, 43, [50, 57]),
            (4, 41, [48, 52, 57]),
            (7, 38, [45, 50]),
            (9, 43, [50, 55, 59]),
        ],
        [
            (0, 41, [48, 52, 57]),
            (2, 43, [50, 57]),
            (3, 38, [45, 53]),
            (7, 43, [50, 55]),
            (9, 36, [48, 52, 55]),
        ],
    ),
    (
        -3,
        "22222000",
        (68, 68, 70, 62, 71, 64, 56, 55),
        [
            (0, 38, [45, 53, 60]),
            (3, 43, [50, 57]),
            (4, 45, [52, 60]),
            (7, 41, [48, 55]),
            (9, 43, [50, 59]),
        ],
        [
            (0, 38, [45, 53, 60]),
            (2, 43, [50, 55]),
            (3, 41, [48, 57]),
            (5, 38, [45, 53]),
            (7, 43, [50, 55]),
        ],
    ),
    (
        0,
        "00000220",
        (56, 58, 62, 58, 64, 74, 62, 54),
        [
            (0, 26, [45, 50, 53]),
            (3, 31, [47, 50, 57]),
            (4, 29, [48, 53, 57]),
            (7, 38, [45, 53]),
            (9, 31, [47, 50, 55]),
        ],
        [
            (0, 29, [48, 53, 57]),
            (2, 31, [47, 50, 55]),
            (3, 38, [45, 50, 53]),
            (7, 31, [47, 50, 57]),
            (9, 36, [48, 52, 55]),
        ],
    ),
]


# User's second grid, keeping the tonal centre of each paired welcome.
FAREWELL = ((65,), (71,), (72,), (76,), (72,), (59, 67), (62, 71))
BEDS90 = (
    [(0, 43, [50, 57]), (2, 36, [52, 55]), (6, 43, [50]), (8, 43, [47, 55])],
    [(0, 38, [45, 53]), (2, 41, [48, 57]), (6, 40, [47, 55]), (8, 43, [50, 57])],
    [(0, 43, [50, 55]), (2, 45, [52, 55]), (6, 40, [47, 52]), (8, 43, [50, 55])],
    [
        (0, 31, [50, 57]),
        (2, 36, [48, 52, 55]),
        (6, 40, [47, 55]),
        (8, 31, [47, 50, 55]),
    ],
    [
        (0, 38, [45, 53, 60]),
        (2, 41, [48, 52, 57]),
        (6, 43, [50, 55]),
        (8, 43, [47, 50, 57]),
    ],
    [
        (0, 31, [50, 57]),
        (2, 29, [48, 52, 57]),
        (6, 36, [48, 52, 55]),
        (8, 31, [47, 50, 55]),
    ],
)


def goodbye90(note, index, leads):
    for j, (step, notes) in enumerate(
        zip((0, 1, 2, 3, 4, 6, 8), FAREWELL, strict=True)
    ):
        ch = int(leads[j if j < 5 else j + 1])
        velocity = (62, 56, 62, 69, 57, 51, 54)[j] + (7 if ch == 2 else 0)
        hold = (442 if index == 0 else 514) if j < 4 else (475, 502, 866)[j - 4]
        for key in notes:
            note(ch, step * 480, key, velocity - (6 if key < 65 else 0), hold)
        if index in (2, 4, 5) and j in (0, 3, 6):
            note(4, step * 480 + 32, notes[-1], 40, 510)


def paired90(note, index, leads, up):
    # Reprise the welcome cadence twice. No pickups, strums or staggered dyads.
    _, bass, keys = up[-1]
    middle = [
        (48, [52, 55]),
        (45, [52, 60]),
        (41, [48, 57]),
        (48, [43, 52, 55]),
        (45, [48, 52, 55]),
        (41, [48, 52, 57]),
    ][index]
    for t, root, voicing, hold in [
        (0, bass, keys, 910),
        (960, *middle, 1340),
        (2880, bass, keys, 1700),
    ]:
        note(1, t, root + 12 if root < 36 else root, 41, hold)
        for j, key in enumerate(voicing):
            note(3, t, key - 12 if root < 36 and not j else key, 37 - 3 * j, hold - 50)
    for j, (step, notes) in enumerate(
        zip((0, 1, 2, 3, 4, 6, 8), FAREWELL, strict=True)
    ):
        ch = int(leads[(0, 1, 2, 3, 4, 6, 7)[j]])
        # Two pairs start on the root of the welcome closing chord.
        if j == 0 and index in (1, 4):
            notes = (67,)
        velocity = (58, 54, 62, 66, 55, 48, 51)[j] + (8 if ch == 2 else 0)
        for key in notes:
            note(
                ch,
                step * 480,
                key,
                velocity - (6 if key < 65 else 0),
                (454, 415, 470, 462, 470, 460, 825)[j],
            )
        if j in (0, 3, 6) and ch == 0:
            note(4, step * 480, notes[-1] - 12, 33, 396)


def score(i, *, revised=False, paired=False):
    index, bye = divmod(i, 2)
    shift, leads, vels, up, down = TAKES[index]
    events = []

    def emit(t, *data):
        events.append((t, bytes(data)))

    paired = paired and bye
    alternate = (revised or paired) and bye
    tempo = round(60_000_000 / 90) if alternate else TEMPO
    emit(0, 255, 81, 3, *tempo.to_bytes(3, "big"))
    for c, (instrument, pan, gain, room) in enumerate(
        [
            (0, 65, 109, 46),
            (42, 55, 73 if index >= 3 else 58, 39),
            (46, 79, 105, 57),
            (0, 50, 82, 45),
            (46, 44, 71, 62),
        ]
    ):
        emit(0, 192 + c, instrument)
        for cc, v in ((7, gain), (10, pan), (91, room), (93, 0)):
            emit(0, 176 + c, cc, v)

    def note(ch, t, key, vel, hold):
        emit(t, 144 + ch, key + shift, vel)
        emit(t + hold, 128 + ch, key + shift, 42)

    bed = BEDS90[index] if alternate else down if bye else up
    for j, (step, bass, keys) in enumerate(() if paired else bed):
        t = step * 480
        end = bed[j + 1][0] * 480 if j + 1 < len(bed) else (4650 if alternate else 5130)
        note(
            1,
            t + 10,
            bass + 12 if bass + shift < 36 else bass,
            49 if bye else 53,
            end - t - 55,
        )
        for n, k in enumerate(keys):
            delay = 25 + n * (47 if index in (2, 4) else 22)
            note(
                3,
                t + delay,
                k - 12 if bass < 36 and n == 0 else k,
                43 - n * 3 - (3 if bye else 0),
                end - t - delay - 8,
            )
        if index in (1, 3, 5) and end - t >= 930 and not (index == 5 and step == 0):
            for n, k in enumerate(keys[::-1] if bye else keys):
                if alternate and 190 + 235 * n >= 480 and step in (6, 8):
                    break
                note(4, t + 190 + 235 * n, k + 12, 37 - 3 * n, 520)
    tune = list(DOWN if bye else UP)
    if bye and index in (2, 3, 5):
        tune[-1] = (55, 60)
    if paired:
        paired90(note, index, leads, up)
    elif alternate:
        goodbye90(note, index, leads)
    for j, (step, pitch) in enumerate(
        () if alternate else zip(GRID, tune, strict=True)
    ):
        t = 480 * step
        hold = (425 if index == 0 else 555) if j < 5 else (685, 558, 819)[j - 5]
        if j == 5 and bye:
            hold = 710
        for k in pitch if isinstance(pitch, tuple) else (pitch,):
            v = (
                vels[j]
                if not bye
                else (69, 64, 56, 61, 58, 54, 51, 49)[j] + (7 if leads[j] == "2" else 0)
            )
            note(int(leads[j]), t, k, v - (7 if j >= 6 and k == pitch[0] else 0), hold)
        if index in (2, 4, 5) and j in (0, 5, 7):
            k = pitch if j != 7 else pitch[-1]
            note(4, t + 39, k + 12 if k < 62 else k, 44, 590)
    # Soften the cello release before the room tail.
    for j in range(13):
        emit((4180 if alternate else 4660) + 43 * j, 177, 11, round(122 * (1 - j / 12)))
    track = bytearray()
    previous = 0
    for t, msg in sorted(events, key=lambda e: e[0]):
        track += vlq(t - previous) + msg
        previous = t
    track += vlq(5900 - previous) + bytes((255, 47, 0))
    return (
        b"MThd" + pack(">IHHH", 6, 0, 1, PPQ) + b"MTrk" + pack(">I", len(track)) + track
    )


def render(root, target, original=None, *, farewell=None, paired=False):
    (exe,) = root.glob("fs/*/bin/fluidsynth.exe")
    bank = root / "gs.sf2"
    if sys.byteorder != "little" or sha256(bank.read_bytes()).hexdigest() != BANK:
        raise ValueError("bank or platform")
    target.mkdir()
    raw = target / "work"
    raw.mkdir()
    parts = []
    for i, name in enumerate(NAMES):
        mid = raw / (name + ".mid")
        mid.write_bytes(
            farewell(i // 2)
            if farewell and i % 2
            else score(i, revised=original is not None, paired=paired)
        )
        if original is not None and i % 2 == 0:
            old = original / (name + ".wav")
            data = pcm(old)
            save(target / old.name, data)
            if old.read_bytes() != (target / old.name).read_bytes():
                raise ValueError("changed welcome")
            parts.append(data)
            continue
        out = raw / (name + ".wav")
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
                str(RATE),
                "-g",
                "0.36",
                "-C",
                "0",
                "-o",
                "synth.reverb.room-size=0.73",
                "-o",
                "synth.reverb.damp=0.57",
                "-o",
                "synth.reverb.level=0.42",
                str(bank),
                str(mid),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        with wave.open(str(out), "rb") as f:
            samples = array("h", f.readframes(4 * RATE))
        if len(samples) != 8 * RATE or max(map(abs, samples)) >= 32767:
            raise ValueError(name)
        fade = RATE * 54 // 100
        for j in range(fade):
            g = sin(pi * j / (2 * fade)) ** 2
            for c in (1, 2):
                samples[-2 * j - c] = round(samples[-2 * j - c] * g)
        cut = raw / (name + "-cut.wav")
        save(cut, samples.tobytes())
        data = pcm(cut)
        if data in parts or max(map(abs, array("h", data))) != PEAK:
            raise ValueError("invalid take")
        save(target / out.name, data)
        parts.append(data)
        print(name, flush=True)
    save(target / "listen.wav", bytes(2 * RATE).join(parts))
    if original is not None:
        save(target / "goodbye.wav", bytes(2 * RATE).join(parts[1::2]))
    archive = target / (
        "OASIS69-Motif93.zip" if original is None else "OASIS69-Goodbye90.zip"
    )
    if farewell:
        archive = target / "OASIS69-Rubato.zip"
    if paired:
        archive = target / "OASIS69-Pairs.zip"
        for i in range(0, len(parts), 2):
            save(
                target / (NAMES[i].removesuffix("-welcome") + "-pair.wav"),
                parts[i] + bytes(2 * RATE) + parts[i + 1],
            )
    with ZipFile(archive, "x", compression=ZIP_DEFLATED) as z:
        for f in sorted(target.glob("*.wav")):
            z.write(f, f.name)
    with ZipFile(archive) as z:
        if (
            len(z.namelist()) != 13 + int(original is not None) + 6 * int(paired)
            or z.testzip()
        ):
            raise ValueError("archive")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("original", nargs="?", type=Path)
    parser.add_argument("--paired", action="store_true")
    args = parser.parse_args()
    if args.paired and not args.original:
        parser.error("paired mode requires original welcomes")
    render(
        args.root.resolve(), args.target.resolve(), args.original, paired=args.paired
    )
