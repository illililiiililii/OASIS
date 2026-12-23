"""Wall time inside the longest complete video DATA gap. Inclusive spans may overlap."""

from collections import Counter
from pathlib import Path

from oasis64_stages import MAX_ROWS, ROW


def measure(rows):
    if not rows or len(rows) >= MAX_ROWS:
        raise ValueError("empty or saturated")
    video = [r[0] for r in rows if r[2:5] == (1, 3, 0)]
    left, right = max(zip(video, video[1:]), key=lambda p: p[1] - p[0])
    if right <= left:
        raise ValueError("empty gap")
    spans = {78: ("aac", 4, 79), 72: ("wave", 4, 73), 92: ("dsp", 3, 93)}
    opened = {}
    counts = Counter()
    total = Counter()
    overlap = 0
    # These are BearSSL record input marks, not AAP fragment boundaries.
    # Attribute silence to stages only within the selected DATA interval.
    marks = [r[0] for r in rows if left < r[0] < right and r[2:4] == (68, 3)]
    edges = [left, *marks, right]
    index = max(range(len(edges) - 1), key=lambda i: edges[i + 1] - edges[i])
    start, end = edges[index : index + 2]
    silence = {
        "position": (
            "no_mark"
            if not marks
            else "before"
            if not index
            else "after"
            if index == len(marks)
            else "between"
        ),
        "ms": (end - start) / 1e6,
        "music": sum(start < r[0] < end and r[2:5] == (1, 4, 0) for r in rows),
        "usb_returns": sum(start < r[0] < end and r[2:4] == (76, 1) for r in rows),
    }
    prev = rows[0][0]
    for now, _, kind, ch, a, *_ in rows:
        if now < prev or (kind, ch) == (94, 3):
            raise ValueError("bad clock or failed DSP")
        step = max(0, min(right, now) - max(left, prev))
        for name in opened:
            total[name] += step
        if "aac" in opened and "dsp" in opened:
            overlap += step
        prev = now
        if left < now < right:
            if (kind, ch, a) == (1, 4, 0):
                counts["music"] += 1
            if (kind, ch) == (68, 3):
                counts["video_reads"] += 1
            if (kind, ch) == (76, 1):
                counts["usb_returns"] += 1
        for start, (name, channel, end) in spans.items():
            if ch != channel or kind not in (start, end):
                continue
            if kind == start:
                if name in opened:
                    raise ValueError("nested span")
                opened[name] = now
            else:
                if name not in opened:
                    raise ValueError("orphan completion")
                if opened.pop(name) < right and now > left:
                    counts[name] += 1
    if opened:
        raise ValueError("unfinished span")
    dsp = any(r[2:4] == (92, 3) for r in rows)
    return {
        "gap_ms": (right - left) / 1e6,
        "counts": dict(counts),
        "video_tls_silence": silence,
        "aac_ms": total["aac"] / 1e6,
        "wave_ms": total["wave"] / 1e6,
        "dsp_ms": total["dsp"] / 1e6 if dsp else None,
        "aac_dsp_ms": overlap / 1e6 if dsp else None,
    }


if __name__ == "__main__":
    import sys

    for directory in sys.argv[1:]:
        p = Path(directory)
        print(p.name, measure(list(ROW.iter_unpack((p / "stages64.bin").read_bytes()))))
