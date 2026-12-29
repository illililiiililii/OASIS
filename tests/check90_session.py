"""Recalculate the two bounded, hands-off BT windows. Read only counters, never phone contents."""
from datetime import datetime
import json
from pathlib import Path
from statistics import mean

BASE = Path(__file__).resolve().parents[2] / 'Workspace' / 'astra90'
T0 = datetime.fromisoformat('2026-12-29T15:17:21+09:00').timestamp()  # Approximate PC guest start.
WINDOWS = (('parallel_ce', 1410, 1590), ('after_ce', 1885, 2065))


def observed():
    with (BASE / 'live2.out').open('rb') as stream:
        for line in stream:
            if not line.endswith(b'\n') or not line.startswith(b'live90 '):
                continue
            fields = line.split()[1:]
            if float(fields[0]) < WINDOWS[0][1]:
                continue
            if float(fields[0]) > WINDOWS[-1][-1]:
                break
            assert len(fields) == 18
            yield list(map(float, fields))


def resources():
    with (BASE / 'use90bt.jsonl').open('rb') as stream:
        for line in stream:
            if not line.endswith(b'\n'):
                continue
            ts, cores, processes = json.loads(line)
            if ts - T0 > WINDOWS[-1][-1]:
                break
            cpu, rss, handles, threads, totals = processes['9892']
            assert len(cores) == 12
            yield ts - T0, rss / 2**20, handles, threads, mean(cores), cpu, totals


def summarize(rows, samples, lo, hi):
    period = [r for r in rows if lo <= r[0] <= hi]
    assert len(period) > 30 and period[-1][0] - period[0][0] >= 168
    assert all(r[9:14] == [1, 3, 3, 2, 0] for r in period)
    assert len({r[2] for r in period}) == 1
    for a, b in zip(period, period[1:]):
        assert 0 < b[0] - a[0] <= 11 and all(x <= y for x, y in zip(a, b))
    delta = [b-a for a, b in zip(period[0], period[-1])]
    pool = [r for r in samples if lo <= r[0] <= hi]
    assert len(pool) >= 80
    start, end = pool[0], pool[-1]
    cpu_percent = 100 / (end[0] - start[0])
    busiest = max(end[6][t] - start[6][t] for t in start[6].keys() & end[6].keys())
    return dict(start=period[0][0], end=period[-1][0], n=len(period),
                elapsed_s=round(delta[0], 3), guest_rate=round(delta[1]/32768/delta[0], 4),
                changed_lcd=int(delta[4]), fps=round(delta[4]/delta[0], 3),
                lcd_ms_poll=round(1000*delta[5]/delta[3], 3),
                output_errors=int(delta[-1]), dma_media_delta=int(delta[14]),
                pc_mean_pct=round(mean(r[4] for r in pool), 2),
                process_one_cpu_pct=round((end[5]-start[5])*cpu_percent, 2),
                busiest_one_cpu_pct=round(busiest*cpu_percent, 2),
                rss_mib_range=[round(f(r[1] for r in pool), 2) for f in (min, max)],
                handles_range=[f(r[2] for r in pool) for f in (min, max)],
                threads_range=[f(r[3] for r in pool) for f in (min, max)])


if __name__ == '__main__':
    if not __debug__:
        raise ValueError('checks required')
    metrics, usage = list(observed()), list(resources())
    print(json.dumps({name: summarize(metrics, usage, lo, hi) for name, lo, hi in WINDOWS}, indent=2))
