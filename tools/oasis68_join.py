"""Pair scalar host video headers with CE TLS input by order and byte conservation."""

import itertools
from collections import Counter, deque
from pathlib import Path

from oasis64_stages import MAX_ROWS, ROW


def video_frames(rows):
    if not 0 < len(rows) < MAX_ROWS:
        raise ValueError("empty or saturated")
    pending = deque()
    opened = False
    number = remaining = 0
    first = last = previous = 0
    frames = []
    for i, (now, _, kind, ch, a, b, *_) in enumerate(rows):
        if now < previous:
            raise ValueError("clock")
        previous = now
        if ch != 3:
            continue
        if kind == 95:
            size, flags = divmod(b, 4)
            number += 1
            if a != number or not size or bool(flags & 1) == opened:
                raise ValueError("sequence or fragment flags")
            opened = not flags & 2
            pending.append((i, now, a, flags, size))
        if kind == 68:
            if not remaining:
                if not pending:
                    raise ValueError("missing header")
                ix, host, n, flags, remaining = pending.popleft()
                first = now
            if b != remaining or not 0 < a <= b:
                raise ValueError("TLS length")
            remaining -= a
            if not remaining:
                last = now
                frames.append((ix, host, n, flags, first, last))
    if remaining or pending or opened or len(frames) < 2:
        raise ValueError("unfinished trace")
    return frames


def join(rows, *, music_only=False):
    frames = video_frames(rows)
    number = len(frames)
    pairs = itertools.pairwise(frames)
    if music_only:
        pairs = (
            (p, q)
            for p, q in pairs
            if any(r[2:5] == (1, 4, 0) for r in rows[p[0] + 1 : q[0]])
        )
    selected = max(pairs, key=lambda p: p[1][1] - p[0][1], default=None)
    if selected is None:
        return None
    before, after = selected
    window = rows[before[0] + 1 : after[0]]
    counts = Counter((r[2], r[3], r[4]) for r in window)
    spans = {}
    overlap = prev = 0
    starts = {}
    for t, _, k, c, *_ in rows:
        if "dsp" in starts and "aac" in starts:
            overlap += t - prev
        prev = t
        for name, h, lo, hi in [
            ("dsp", 3, 92, 93),
            ("aac", 4, 78, 79),
            ("read", 1, 75, 76),
        ]:
            if c != h:
                continue
            if k == lo:
                if name in starts:
                    raise ValueError("nested operation")
                starts[name] = t
            elif k == hi or (name == "read" and k == 77):
                if name not in starts:
                    raise ValueError("unpaired completion")
                start = starts.pop(name)
                spans.setdefault(name, []).append((start, t))
            elif name == "dsp" and k == 94:
                raise ValueError("DSP failure")
    if starts:
        raise ValueError("unfinished operation")

    def inside(x, y):
        return max(0, min(after[1], y) - max(before[1], x))

    # Include only STOPs observable before the next fragment enters TLS.
    stops = [
        r[0]
        for r in rows[before[0] + 1 :]
        if r[0] <= after[4] and r[2:5] == (1, 4, 0x8002)
    ]
    acks = [r[0] for r in window if r[2:5] == (2, 3, 0x8004)]
    return {
        "headers": number,
        "stops": len(stops),
        "stop_minus_header_ms": (stops[0] - after[1]) / 1e6
        if len(stops) == 1
        else None,
        "video_acks": len(acks),
        "last_video_ack_to_header_ms": (after[1] - acks[-1]) / 1e6 if acks else None,
        "guest_gap_ms": (rows[after[0]][1] - rows[before[0]][1]) * 1000 / 32768,
        "reads": sum(r[2:4] == (76, 1) for r in window),
        "read_errors": sum(r[2:4] == (77, 1) for r in window),
        "prev_host_to_tls_end_ms": (before[5] - before[1]) / 1e6,
        "usb_bytes": sum(r[5] for r in window if r[2:4] == (76, 1)),
        "resume_header": after[2],
        "resume": "new" if after[3] & 1 else "continuation",
        "host_gap_ms": (after[1] - before[1]) / 1e6,
        "next_host_to_tls_ms": (after[4] - after[1]) / 1e6,
        "next_tls_body_ms": (after[5] - after[4]) / 1e6,
        "music": counts[1, 4, 0],
        "guide": counts[1, 6, 0],
        "gap_ms": {k: sum(inside(x, y) for x, y in v) / 1e6 for k, v in spans.items()},
        "session_overlap_ms": overlap / 1e6,
    }


if __name__ == "__main__":
    import sys

    data = list(ROW.iter_unpack((Path(sys.argv[1]) / "stages64.bin").read_bytes()))
    print("all", join(data))
    print("music", join(data, music_only=True))
