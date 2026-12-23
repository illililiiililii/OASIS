"""Pair local stage markers without accepting an abandoned FIFO as paid."""

from collections import Counter
from statistics import median

from oasis65_overlap import MAX_ROWS, ROW, publication


def ledger(rows, *, rejoin=False):
    if not rows or len(rows) >= MAX_ROWS:
        raise ValueError("missing or saturated capture")
    head = peak = prior_peak = decoded = grants = 0
    fifo = []
    borrowed = job = finished = credit = stopping = None
    stop = False
    resets = []
    counts = Counter()
    awaiting_marker = None
    video = []
    delays = []
    pressure = []
    previous = (-1, -1)
    # Mark 11 is emitted before the ordinary receive_shared_audio call.
    # Only an explicit PC admission marker may retract that provisional tail.
    provisional = None
    rejected = []
    retiring = False
    in_pressure = config = False
    for ns, t, kind, ch, a, b, seq, _ in rows:
        if ns < previous[0] or t < previous[1]:
            raise ValueError("non-monotone clock")
        previous = ns, t
        if kind == 88:
            if borrowed is not None or job is None:
                raise ValueError("unexpected borrow")
            borrowed = ch, a
            counts["body"] += 1
            if ch == 3:
                counts["video_body"] += 1
        elif kind == 89:
            if borrowed != (ch, a) or awaiting_marker is not None:
                raise ValueError("body mismatch")
            borrowed = None
        elif borrowed and kind in (2, 70, 71, 72, 73, 85, 86, 87):
            raise ValueError("send, playback or stop inside borrowed TLS body")
        if ch != 4:
            continue
        if retiring and kind != 85:
            raise ValueError("missing retirement after admission rejection")
        if kind == 96:
            if (
                borrowed
                or stopping
                or credit
                or job
                or not fifo
                or provisional is None
                or provisional != (fifo[-1], seq)
                or (a, b) != (head, len(fifo) - 1)
                or fifo[-1][1] != (a + b) % 8
            ):
                raise ValueError("unverified admission rejection")
            rejected.append(fifo.pop())
            retiring = True
            peak = prior_peak
            provisional = None
            continue
        provisional = None
        if kind == 1 and a == 0x8001:
            if counts["start"] or counts["data"]:
                if not rejoin:
                    raise ValueError("single START required")
                # ADTS restart without a second configuration. Do not carry
                # any pending job, slot, borrowed body or ACK over STOP.
                if (
                    not stop
                    or not counts["non_fifo_ack"]
                    or not resets
                    or resets[-1][:2] != (seq, True)
                    or config
                    or head
                    or fifo
                    or any(
                        x is not None
                        for x in (job, credit, borrowed, stopping, finished)
                    )
                    or in_pressure
                ):
                    raise ValueError("unretired restart")
            counts["start"] += 1
            stop = False
        elif kind == 1 and a == 1:
            if not counts["start"] or config or counts["non_fifo_ack"] or stop:
                raise ValueError("ambiguous codec configuration")
            config = True
        elif kind == 1 and a == 0:
            if not counts["non_fifo_ack"] or stop:
                raise ValueError("DATA outside session")
            counts["data"] += 1
        elif kind == 1 and a == 0x8002:
            stop = True
            counts["stop"] += 1
        elif kind == 74:
            if seq != counts["data"] or seq != decoded + 1:
                raise ValueError("unattributed PCM job")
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
            if borrowed:
                awaiting_marker = (job[1], len(fifo) + 1)
            if borrowed and borrowed[0] == 3:
                video.append([job[0], delay])
            if not borrowed:
                provisional = (job, seq)
                prior_peak = peak
            fifo.append(job)
            peak = max(peak, len(fifo))
            job = finished = None
            decoded += 1
        elif kind == 84:
            if (
                not borrowed
                or awaiting_marker != (a, b)
                or not fifo
                or fifo[-1][1] != a
                or len(fifo) != b
            ):
                raise ValueError("wrong borrowed tail")
            awaiting_marker = None
            counts["published_inside"] += 1
        elif kind == 2 and a == 0x8004:
            if credit is not None or stop:
                raise ValueError("unpaired ACK")
            if not fifo:
                if not config or counts["data"] or stop:
                    raise ValueError("credit without PCM or configuration")
                config = False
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
            retiring = False
            stopping = (seq, stop, fifo[:])
        elif kind == 86:
            if not stopping or a or b:
                raise ValueError("unconfirmed release")
            resets.append(stopping)
            fifo = []
            head = 0
            stopping = None
        elif kind == 90:
            if in_pressure or (a, b) != (head, 8) or len(fifo) != 8:
                raise ValueError("incorrect full ring")
            in_pressure = True
            counts["pressure"] += 1
        elif kind == 91:
            if not in_pressure or a != len(fifo):
                raise ValueError("wrong relief depth")
            in_pressure = False
            pressure.append((a, b))
    if (
        any((stopping, credit, borrowed, job, fifo, retiring))
        or len(pressure) != counts["pressure"]
    ):
        raise ValueError("unfinished lifetime")
    if not decoded or decoded != grants + len(rejected) + sum(
        len(x[2]) for x in resets
    ):
        raise ValueError("unaccounted PCM")
    return {
        **({"preempted_before_enqueue": rejected} if rejected else {}),
        "discarded_before_stop": sum(len(x[2]) for x in resets if not x[1]),
        "discarded_after_stop": sum(len(x[2]) for x in resets if x[1]),
        "counts": dict(counts),
        "decoded": decoded,
        "grants": grants,
        "peak": peak,
        "pressure_full": sum(a == 8 for a, b in pressure),
        "pressure_max_ms": max((b for a, b in pressure), default=0),
        "median_ms": round(median(delays), 3),
        "max_ms": max(delays),
        "video_ms": video,
        "resets": resets,
        "worker": publication(rows),
    }


if __name__ == "__main__":
    import json
    import sys
    from pathlib import Path

    print(json.dumps(ledger(list(ROW.iter_unpack(Path(sys.argv[1]).read_bytes())))))
