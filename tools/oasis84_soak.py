"""Validate complete PC DSP replay series and summarize resource samples."""
import json
from statistics import median


def series(rows, cycles, frames):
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
    return dict(cycles=cycles, retired=cycles*frames, seconds=previous, window=width, resources=stats)


if __name__ == "__main__":
    import sys
    from pathlib import Path
    path, cycles, frames = sys.argv[1:]
    rows = [json.loads(s) for s in Path(path).read_text(encoding="utf-8-sig").splitlines()]
    print(json.dumps(series(rows, int(cycles), int(frames)), indent=2))
