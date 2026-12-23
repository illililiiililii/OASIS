"""Reconcile complete media messages against successful sends, per START.
No inference of phone delivery or of an ACK grant from queue admission.
"""

import json
import sys
from pathlib import Path

from oasis64_stages import MAX_ROWS, ROW


def reconcile(rows):
    if not 0 < len(rows) < MAX_ROWS:
        raise ValueError("missing or saturated trace")
    active = {}
    result = []
    last = 0
    for t, _, kind, ch, code, size, *_ in rows:
        if t < last:
            raise ValueError("unordered trace")
        last = t
        if ch not in (3, 4, 6):
            continue
        if kind == 1 and code == 0x8001:
            if ch in active:
                raise ValueError("overlapping START")
            active[ch] = dict(channel=ch, config=0, data=0, ack=0, peak=0, pending=0)
            result.append(active[ch])
            continue
        s = active.get(ch)
        if kind == 1 and code in (0, 1):
            if not s:
                raise ValueError("media outside START")
            s["data" if code == 0 else "config"] += 1
            s["pending"] += 1
            s["peak"] = max(s["peak"], s["pending"])
        elif kind == 2 and code == 0x8004:
            if not s or not s["pending"]:
                raise ValueError("unmatched ACK")
            s["ack"] += 1
            s["pending"] -= 1
        elif kind == 1 and code in (0x8002, 9) and s:
            s["end"] = "stop" if code == 0x8002 else "close"
            del active[ch]
        elif kind == 102 and ch == 3:
            prior = next((x for x in reversed(result) if x["channel"] == ch), None)
            if not prior or prior.get("end") != "stop" or "worker" in prior:
                raise ValueError("unmatched STOP observation")
            prior["worker"] = code
            if code:
                prior["worker_code"] = size
    return result


def gap_credit(rows):
    """Host-wall residence of complete messages, not downstream playout time."""
    from oasis68_join import join

    reconcile(rows)
    span = join(rows, music_only=True)
    if not span:
        return None
    i = span["resume_header"] - 2
    lo, hi = [r[0] for r in rows if r[2:4] == (95, 3)][i : i + 2]
    if hi <= lo:
        raise ValueError("invalid observation interval")
    outstanding = {3: 0, 4: 0}
    previous = lo
    idle = both = area = 0
    for now, _, k, ch, msg, *_ in rows:
        dt = max(0, min(now, hi) - previous)
        previous += dt
        if outstanding[3] == 0:
            idle += dt
            if outstanding[4]:
                both += dt
        area += dt * outstanding[4]
        if now >= hi:
            break
        if ch not in outstanding:
            continue
        if k == 1 and msg in (0x8001, 0x8002, 9):
            outstanding[ch] = 0
        elif k == 1 and msg in (0, 1):
            outstanding[ch] += 1
        elif k == 2 and msg == 0x8004:
            outstanding[ch] -= 1
    return dict(
        resume=span["resume"],
        gap_ms=(hi - lo) / 1e6,
        video_clear_ms=idle / 1e6,
        video_clear_music_pending_ms=both / 1e6,
        avg_music_pending=area / (hi - lo),
        before_header=outstanding,
    )


if __name__ == "__main__":
    print(json.dumps(reconcile(list(ROW.iter_unpack(Path(sys.argv[1]).read_bytes())))))
