"""Measure wall-time intersection, not CPU utilisation or physical DMA."""

import json
from pathlib import Path

from oasis64_stages import MAX_ROWS, ROW


def analyze(rows, spans):
    from oasis68_join import join

    result = overlap(rows, spans)
    gap = join(rows, music_only=True)
    if gap:
        headers = [r[0] for r in rows if r[2:4] == (95, 3)]
        n = gap["resume_header"]
        lo, hi = headers[n - 2 : n]
        if abs((hi - lo) / 1e6 - gap["host_gap_ms"]) > 0.001:
            raise ValueError("wrong header index")
        result["music_gap_ms"] = gap["host_gap_ms"]
        result["worker_inside_gap_ms"] = (
            sum(max(0, min(hi, b) - max(lo, a)) for a, b in spans) / 1e6
        )
    return result


def overlap(rows, spans):
    if not 0 < len(rows) < MAX_ROWS or not 0 < len(spans) <= 1024:
        raise ValueError("missing or saturated")
    end = total = last = 0
    for start, stop in spans:
        if not (type(start) is type(stop) is int and end <= start < stop):
            raise ValueError("invalid worker interval")
        total += stop - start
        end = stop
    active = None
    i = hits = reads = ns = count = 0
    j = inside = next70 = 0
    for now, _, k, c, *_ in rows:
        if now < last or (c == 3 and k in (92, 93, 94)):
            raise ValueError("unordered or synchronous trace")
        last = now
        if (k, c) == (78, 4):
            if active is not None:
                raise ValueError("nested audio")
            active = now
        if (k, c) == (79, 4):
            if active is None:
                raise ValueError("orphan audio")
            count += 1
            before = ns
            while i < len(spans) and spans[i][0] < now:
                a, b = spans[i]
                ns += max(0, min(now, b) - max(active, a))
                if b > now:
                    break
                i += 1
            hits += ns > before
            active = None
        while j < len(spans) and spans[j][1] <= now:
            next70 += (k, c) == (70, 3)
            j += 1
        if j < len(spans) and spans[j][0] <= now:
            inside += 1
            reads += (k, c) == (76, 1)
    if active is not None or end > last:
        raise ValueError("truncated observation")
    return {
        "worker": len(spans),
        "markers_inside": inside,
        "next_video70": next70,
        "worker_ms": total / 1e6,
        "aac": count,
        "overlapping_aac": hits,
        "intersection_ms": ns / 1e6,
        "usb_returns_inside": reads,
    }


if __name__ == "__main__":
    import sys

    base = Path(sys.argv[1])
    print(
        analyze(
            list(ROW.iter_unpack((base / "stages64.bin").read_bytes())),
            json.loads((base / "worker69.json").read_text()),
        )
    )
