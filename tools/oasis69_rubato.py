"""Six individually phrased endings for the paired OASIS 69 welcomes."""

import sys
from pathlib import Path
from struct import pack

from oasis69_motif import TAKES, render, vlq

# Onsets in ms, upper voice, dynamic contour, penultimate and final lower
# notes, lead instrument (piano/harp), then cello and rolled piano voicings.
PHRASES = [
    (
        [37, 359, 586, 971, 1414, 1980, 2598],
        [66, 71, 72, 76, 72, 67, 71],
        [52, 50, 61, 66, 52, 46, 50],
        [59, 62],
        "0000000",
        [(0, 43, [50, 57]), (554, 40, [48, 55]), (1929, 43, [50, 55])],
    ),
    (
        [53, 312, 608, 976, 1406, 1925, 2534],
        [65, 69, 72, 76, 74, 67, 64],
        [53, 58, 62, 64, 54, 48, 51],
        [59, 60],
        "2220000",
        [
            (0, 38, [45, 53]),
            (574, 41, [48, 57]),
            (1377, 43, [50, 55]),
            (2458, 36, [48, 55]),
        ],
    ),
    (
        [41, 386, 633, 1060, 1448, 2038, 2631],
        [65, 70, 72, 74, 72, 67, 65],
        [55, 52, 60, 64, 55, 47, 48],
        [58, 57],
        "0002200",
        [(0, 46, [53, 62]), (1390, 48, [55, 60]), (2544, 41, [48, 53])],
    ),
    (
        [67, 437, 641, 1024, 1460, 2077, 2698],
        [66, 71, 72, 76, 74, 67, 71],
        [49, 50, 59, 62, 54, 45, 48],
        [59, 62],
        "0000000",
        [
            (0, 43, [38, 50, 57]),
            (588, 48, [43, 52, 55]),
            (1400, 50, [45, 54, 57]),
            (1984, 43, [38, 50, 55]),
        ],
    ),
    (
        [55, 355, 543, 715, 1033, 1505, 2059, 2584],
        [65, 69, 71, 72, 76, 72, 67, 67],
        [50, 53, 43, 60, 63, 53, 44, 48],
        [59, 64],
        "22220020",
        [
            (0, 41, [48, 57]),
            (681, 45, [52, 60]),
            (1967, 43, [50, 55]),
            (2512, 48, [40, 48, 55]),
        ],
    ),
    (
        [46, 392, 598, 953, 1310, 1502, 1995, 2666],
        [65, 71, 72, 76, 74, 72, 67, 64],
        [51, 48, 60, 64, 47, 54, 45, 47],
        [59, 60],
        "00002000",
        [
            (0, 43, [38, 50, 55]),
            (559, 45, [40, 48, 55]),
            (1451, 41, [48, 57]),
            (1942, 43, [50, 55]),
            (2576, 36, [43, 52, 55]),
        ],
    ),
]


def phrase(index):
    times, keys, vel, lower, voices, beds = PHRASES[index]
    shift = TAKES[index][0]
    events = []

    def send(ms, *msg):
        events.append((round(ms * 1.44), bytes(msg)))

    def play(c, ms, key, v, duration):
        send(ms, 144 + c, key + shift, v)
        send(ms + duration, 128 + c, key + shift, 40)

    send(0, 255, 81, 3, *(666667).to_bytes(3, "big"))
    for c, (prog, pan, level, room) in enumerate(
        [
            (0, 65, 110, 45),
            (42, 55, 66 if index >= 3 else 52, 39),
            (46, 76, 103, 54),
            (0, 53, 79, 51),
            (46, 43, 71, 55),
        ]
    ):
        send(0, 192 + c, prog)
        for cc, v in [(7, level), (10, pan), (91, room), (93, 0)]:
            send(0, 176 + c, cc, v)
    # Release passing semitones just before their resolution; let the apex
    # ring. The last two notes breathe after the descending answer.
    for j, (t, k, v, c) in enumerate(zip(times, keys, vel, voices, strict=True)):
        gap = times[j + 1] - t if j + 1 < len(times) else 610
        short = j + 1 < len(keys) and abs(keys[j + 1] - k) <= 1
        length = gap - 32 if short else min(gap + 31, 445)
        if j == len(keys) - 1:
            length = 606
        if j >= len(keys) - 2:
            play(0, t - 24, lower[j - len(keys)], v - 8, length + 12)
        play(int(c), t, k, v + (8 if c == "2" else 0), length)
    for n, (t, bass, chord) in enumerate(beds):
        end = beds[n + 1][0] if n + 1 < len(beds) else 3230
        play(1, t, bass, 45 if n == 0 else 41, end - t - 38)
        for j, k in enumerate(chord):
            start = t + 11 + j * (30 if index >= 3 else 21)
            play(3, start, k, 40 - j * 3, end - start - 26)
    # Independent harp answers in the spaces left by the main voice.
    for t, k, v in [
        [(158, 55, 42), (811, 67, 35), (1672, 64, 36), (2390, 62, 31)],
        [(1148, 69, 38), (1680, 62, 34), (2249, 67, 32)],
        [(181, 58, 40), (887, 65, 35), (1761, 64, 35), (2398, 60, 32)],
        [(217, 55, 43), (815, 64, 36), (1208, 67, 34), (1809, 69, 31), (2352, 62, 33)],
        [(1190, 64, 40), (1675, 69, 34), (2320, 62, 31)],
        [
            (233, 62, 35),
            (777, 64, 39),
            (1136, 69, 34),
            (1761, 65, 37),
            (2261, 62, 34),
            (2719, 67, 37),
        ],
    ][index]:
        play(4, t, k, v, 396)
    for ms, expr in [
        (0, 72),
        (288, 94),
        (818, 106),
        (1174, 111),
        (1560, 95),
        (2064, 86),
        (2590, 92),
        (2790, 85),
        (3031, 53),
        (3275, 0),
    ]:
        send(ms, 177, 11, expr)
    track = bytearray()
    prev = 0
    for tick, msg in sorted(events, key=lambda e: e[0]):
        track += vlq(tick - prev) + msg
        prev = tick
    track += vlq(5760 - prev) + bytes((255, 47, 0))
    return (
        b"MThd" + pack(">IHHH", 6, 0, 1, 960) + b"MTrk" + pack(">I", len(track)) + track
    )


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    render(root, root / "rubato", root / "motif93", farewell=phrase)
