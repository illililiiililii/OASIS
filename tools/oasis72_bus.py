"""Partition host wall time in a complete, music-bearing video gap. PC only."""

from oasis68_join import join
from oasis71_credit import reconcile


def residence(rows, lo, hi):
    if not 0 <= lo < hi:
        raise ValueError("bad window")
    buckets = [0] * 4
    mask = last = 0
    longest = 0
    idle_since = lo
    for t, _, k, ch, *_ in rows:
        if t < last:
            raise ValueError("clock")
        if k not in (75, 76, 77):
            continue
        if ch not in (1, 2):
            raise ValueError("USB direction")
        buckets[mask] += max(0, min(hi, t) - max(last, lo))
        if not mask:
            longest = max(longest, min(hi, t) - max(lo, idle_since))
        if bool(mask & ch) == (k == 75):
            raise ValueError("unpaired USB call")
        mask ^= ch
        last = t
        if not mask:
            idle_since = t
        if t >= hi:
            break
    if last < hi:
        buckets[mask] += hi - max(last, lo)
        if not mask:
            longest = max(longest, hi - max(lo, idle_since))
    return dict(zip(("neither", "read", "write", "both", "longest_idle"),
                    (v / 1e6 for v in (*buckets, longest))))


def window(rows):
    reconcile(rows)
    gap = join(rows, music_only=True)
    if not gap:
        return None
    h = [r[0] for r in rows if r[2:4] == (95, 3)]
    n = gap["resume_header"]
    lo, hi = h[n-2:n]
    return residence(rows, lo, hi)


if __name__ == "__main__":
    import sys
    from pathlib import Path
    from oasis64_stages import MAX_ROWS, ROW

    rows = list(ROW.iter_unpack(Path(sys.argv[1]).read_bytes()))
    if len(rows) >= MAX_ROWS:
        raise ValueError("saturated input")
    if sys.argv[2:] == ["--first-video-stop"]:
        stop = next(i for i, r in enumerate(rows) if r[2:5] == (1, 3, 0x8002))
        rows = rows[:stop + 1]
    print("rows", len(rows), "host_ms", window(rows))
