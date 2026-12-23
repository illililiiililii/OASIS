"""Pair local stage markers without accepting an abandoned FIFO as paid."""

from collections import Counter
from statistics import median
from oasis65_overlap import publication, ROW, MAX_ROWS


def ledger(rows):
    if not rows or len(rows) >= MAX_ROWS:
        raise ValueError("missing or saturated capture")
    head = peak = decoded = grants = 0
    fifo = []
    borrowed = job = finished = credit = stopping = None
    stop = False
    resets = []
    counts = Counter()
    video = []
    delays = []
    pressure = []
    for ns, t, kind, ch, a, b, seq, _ in rows:
        if kind == 88:
            if borrowed is not None or job is None:
                raise ValueError("unexpected borrow")
            borrowed = ch, a
            counts["body"] += 1
            if ch == 3:
                counts["video_body"] += 1
        elif kind == 89:
            if borrowed != (ch, a):
                raise ValueError("body mismatch")
            borrowed = None
        elif borrowed and kind in (2, 70, 71, 72, 73, 85, 86, 87):
            raise ValueError("send, playback or stop inside borrowed TLS body")
        if ch != 4:
            continue
        if kind == 1 and a == 0x8001:
            counts["start"] += 1
            stop = False
        elif kind == 1 and a == 0:
            counts["data"] += 1
        elif kind == 1 and a == 0x8002:
            stop = True
            counts["stop"] += 1
        elif kind == 74:
            if stop or job or len(fifo) >= 8 or a != (head + len(fifo)) % 8:
                raise ValueError("slot conflict")
            job = seq, a
        elif kind == 79:
            if not job or job[1] != a or b != 4096:
                raise ValueError("wrong job")
            finished = t
        elif kind == 11:
            if finished is None or a != 4096:
                raise ValueError("unconfirmed result")
            delay = round((t - finished) / 32.768, 3)
            delays.append(delay)
            if borrowed and borrowed[0] == 3:
                video.append([job[0], delay])
            fifo.append(job)
            peak = max(peak, len(fifo))
            job = finished = None
            decoded += 1
        elif kind == 84:
            if not borrowed or not fifo or fifo[-1][1] != a or len(fifo) != b:
                raise ValueError("wrong borrowed tail")
            counts["published_inside"] += 1
        elif kind == 2 and a == 0x8004:
            if credit is not None:
                raise ValueError("unpaired ACK")
            if not fifo:
                counts["non_fifo_ack"] += 1
            else:
                credit = fifo[0]
        elif kind == 87:
            if not credit or credit != fifo[0] or (a, b) != (head, len(fifo)):
                raise ValueError("wrong credit")
            fifo.pop(0)
            head = (head + 1) % 8 if fifo else 0
            credit = None
            grants += 1
        elif kind == 85:
            if stopping or job or credit or (a, b) != (head, len(fifo)):
                raise ValueError("retirement mismatch")
            stopping = (seq, stop, fifo[:])
        elif kind == 86:
            if not stopping or a or b:
                raise ValueError("unconfirmed release")
            resets.append(stopping)
            fifo = []
            head = 0
            stopping = None
        elif kind == 90:
            counts["pressure"] += 1
        elif kind == 91:
            pressure.append((a, b))
    if (
        any((stopping, credit, borrowed, job, fifo))
        or len(pressure) != counts["pressure"]
    ):
        raise ValueError("unfinished lifetime")
    if not decoded or decoded != grants + sum(len(x[2]) for x in resets):
        raise ValueError("unaccounted PCM")
    return dict(
        counts=dict(counts),
        decoded=decoded,
        grants=grants,
        peak=peak,
        pressure_full=sum(a == 8 for a, b in pressure),
        pressure_max_ms=max((b for a, b in pressure), default=0),
        median_ms=round(median(delays), 3),
        max_ms=max(delays),
        video_ms=video,
        resets=resets,
        worker=publication(rows),
    )


if __name__ == "__main__":
    import sys, json
    from pathlib import Path

    print(json.dumps(ledger(list(ROW.iter_unpack(Path(sys.argv[1]).read_bytes())))))
