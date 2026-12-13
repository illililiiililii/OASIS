"""Check one uncancelled capital scan -> media -> reverse cycle in saved UART.

A status of 13 and ShowRearView do not prove a new LCD frame. Treat this as
ordering evidence only. Timings bracket serial bytes at adjacent host polls.
"""
import argparse
import bisect
import json
import re
from pathlib import Path


EVENTS = {
    "scan": b"REQ_SETSCAN  - START] :  0x17",
    "accepted": b"Resp_SetScan (= 0)",
    "media": b"[MIM -> CPU] [E0 02 14 A5 ",
    "ended": b"Resp_SetScan (= 255)",
    "reverse": b"Rear view status Message received - [2]",
    "on": b"[CBase] ShowRearView==> ON",
    "init": b"RearView CheckVideoStatus IOCTL_CAMERA_INIT_DECODER",
    "state": b"IOCTL_CAMERA_GET_STATE (CamState=13)",
    "release": b"Rear view status Message received - [0]",
    "off": b"[CBase] ShowRearView==> OFF",
}
TOKENS = {v: k for k, v in EVENTS.items()}
TOKENS.update({b"REQ_SETSCAN _ SCAN STOP": "cancel", b"REQ_SETSCAN  - START": "other"})
MATCH = re.compile(b"|".join(map(re.escape, TOKENS)))


def trace(raw):
    """Require a complete first cycle, never splice in a later restart."""
    steps = list(EVENTS)
    marks = {}
    for match in MATCH.finditer(raw):
        key = TOKENS[match.group()]
        if not marks and key != "scan":
            continue
        if key == "reverse" and "reverse" in marks and "release" not in marks:
            continue  # periodic MICOM status
        expected = steps[len(marks)]
        if key != expected:
            raise ValueError(f"Expected {expected}, got {key} at byte {match.start()}")
        marks[key] = match.end()
        if key == "off":
            return marks
    raise ValueError(f"Incomplete cycle, missing {steps[len(marks)]}")


def analyze(serial):
    raw = serial.read_bytes()
    marks = trace(raw)
    samples = [json.loads(line) for line in
               serial.with_suffix("").with_suffix(".rear.jsonl").read_bytes().splitlines()]
    offsets = [row["uart"] for row in samples]
    times = [row["host"] for row in samples]
    if offsets != sorted(offsets) or times != sorted(times) or offsets[-1] > len(raw):
        raise ValueError("Non-monotonic or truncated capture")
    bounds = {}
    for name, offset in marks.items():
        i = bisect.bisect_left(offsets, offset)
        if not 0 < i < len(samples):
            raise ValueError(f"Unbracketed {name}")
        bounds[name] = times[i - 1], times[i]

    def interval(start, end):
        a, b = bounds[start], bounds[end]
        return [round(max(0, b[0] - a[1]), 3), round(b[1] - a[0], 3)]

    return dict(serial=serial.name, offsets=marks,
                ddraw_failures_before_scan=raw[:marks["scan"]].count(b"DirectDrawCreate  FAILED"),
                host_seconds_before_media=interval("accepted", "media"),
                host_seconds_reverse_to_state13=interval("reverse", "state"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("serial", type=Path, nargs="+")
    print(json.dumps([analyze(path) for path in parser.parse_args().serial], indent=2))
