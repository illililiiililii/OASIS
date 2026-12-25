"""Validate complete PC DSP replay series and summarize resource samples."""
import json
from statistics import median


def series(rows, cycles, frames, *, mailbox=False, reset=False):
    if cycles < 2 or frames < 2 or len(rows) != cycles:
        raise ValueError("incomplete replay")
    previous = 0
    for i, row in enumerate(rows, 1):
        if (row["cycle"] != i or row["retired"] != frames or
                row["python_threads"] != 1 or not previous < row["elapsed"] < float("inf")):
            raise ValueError(f"inconsistent replay at {i}")
        previous = row["elapsed"]
    width = min(10, cycles // 2)
    stats = {}
    for name in ("private", "rss", "handles", "threads"):
        values = [row[name] for row in rows]
        if any(type(x) is not int or x <= 0 for x in values):
            raise ValueError(name)
        stats[name] = dict(first=values[0], last=values[-1], peak=max(values),
                           early=median(values[:width]), late=median(values[-width:]))
    result = dict(cycles=cycles, retired=cycles*frames, seconds=previous, window=width, resources=stats)
    if reset and not mailbox:
        raise ValueError('reset check requires mailbox observations')
    if mailbox:
        # Pinned .061 AA/DMB/AA case only. 12 management commands in addition
        # to the pictures. This is not a general EDMA-to-mailbox ratio.
        expected = dict(read=frames+12, w1c=frames+12, transfers=64*frames,
                        distinct_reads=64*frames, already_pending=0,
                        clear_without_distinct_read=0)
        if reset:
            expected.update(blocked_resets=6*frames, released84=7)
        for row in rows:
            for k, v in expected.items():
                if type(row.get(k)) is not int or row[k] != v:
                    raise ValueError(f"cycle {row['cycle']} unexpected {k}")
        result["irq"] = {k:sum(row[k] for row in rows) for k in expected}
    return result


if __name__ == "__main__":
    import sys
    from pathlib import Path
    path, cycles, frames, *flags = sys.argv[1:]
    if flags not in ([], ['--mail84'], ['--reset84']):
        raise ValueError('expected optional --mail84 or --reset84')
    rows = [json.loads(s) for s in Path(path).read_text(encoding="utf-8-sig").splitlines()]
    print(json.dumps(series(rows, int(cycles), int(frames), mailbox=bool(flags),
                            reset=flags == ['--reset84']), indent=2))
