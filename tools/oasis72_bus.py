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
    report = {"whole_ms": residence(rows, lo, hi)}
    report["tail"] = tail(rows, lo, hi)
    return report


def tail(rows, lo, hi):
    """Separate a completed local video send from any later music restart."""
    ack = None
    stop = None
    for i, row in enumerate(rows):
        if not lo <= row[0] < hi:
            continue
        if row[2:5] == (2, 3, 0x8004):
            ack, stop = i, None
        elif ack is not None and stop is None and row[2:5] == (1, 4, 0x8002):
            stop = i
    if ack is None or stop is None or rows[ack][0] >= rows[stop][0]:
        return None
    start, end = rows[ack][0], rows[stop][0]
    part = rows[ack+1:stop]
    # Marker 87 is pending[] sampled inside the successful send callback,
    # before the mixer retires the ticket. This is not a drop count.
    samples = [r[5] for r in part if r[2:4] == (87, 4)]
    return dict(bus_ms=residence(rows, start, end),
                duration_ms=(end-start)/1e6,
                data=sum(r[2:5] == (1, 4, 0) for r in part),
                grant_samples=len(samples), pending_eight=samples.count(8),
                stop_to_header_ms=(hi-end)/1e6,
                restarts=sum(r[2:5] == (1, 4, 0x8001)
                             for r in rows[stop+1:] if r[0] < hi))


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
