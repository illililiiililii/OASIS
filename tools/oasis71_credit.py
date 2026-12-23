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


if __name__ == "__main__":
    print(json.dumps(reconcile(list(ROW.iter_unpack(Path(sys.argv[1]).read_bytes())))))
