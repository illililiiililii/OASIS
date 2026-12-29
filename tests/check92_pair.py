"""Reconcile the A/B/A/B CPU allocation test with both open CE timelines."""
from itertools import pairwise
import json
from statistics import mean

from check91_session import ROOT

WORK = ROOT.parent/'astra92'


def ledger(n):
    records = {}
    for line in (ROOT/f'live{n}.out').read_bytes().splitlines():
        if line.startswith(b'live90 ') and len(line.split()) == 19:
            values = list(map(float,line.split()[1:]))
            records[values[0]] = values
    return records


def trace(source, samples, *, owner):
    lo,hi = samples[0]['first'], samples[-1]['last']
    selected = [v for t,v in source.items() if lo <= t <= hi]
    assert all(0 < b[0]-a[0] < 6 and b[4] >= a[4] for a,b in pairwise(selected))
    assert all(v[9:14] == ([1,2,2,1,0] if owner else [1,0,0,0,0]) for v in selected)
    assert all(v[2] == selected[0][2] and v[17] == 0 for v in selected)
    assert all(b['first'] == a['last'] for a,b in pairwise(samples))
    for s in samples:
        a,b = source[s['first']],source[s['last']]
        assert round((b[1]-a[1])/32768/(b[0]-a[0]),4) == s['guest']
        assert s['lcd'] == b[4]-a[4]
    duration = hi-lo
    delta = int(source[hi][4]-source[lo][4])
    return dict(seconds=round(duration,3), speed=round((source[hi][1]-source[lo][1])/32768/duration,4),
                samples=[s['guest'] for s in samples], unique_lcd=delta, unique_per_sec=round(delta/duration,3),
                process_pct=round(mean(s['cpu_pct'] for s in samples),2),
                top_thread_pct=round(mean(s['top_pct'] for s in samples),2),
                rss_mib=[s['rss'] for s in samples],handles=[s['handles'] for s in samples],
                threads=[s['count'] for s in samples])


def report():
    a,b = ledger(6), ledger(7)
    result = []
    for n in range(1,5):
        raw = [json.loads(row) for row in (WORK/f'pair{n}.out').read_bytes().splitlines()]
        assert len(raw)==4 and all(len(r['system'])==12 for r in raw)
        active,waiting = zip(*(row['emulators'] for row in raw),strict=True)
        assert all(s['affinity'] == list(range(12)) for s in active)
        assert all(s['affinity'] == list(range(0 if n%2 else 4,12)) for s in waiting)
        topology = [round(mean(r['system'][i] for r in raw),1) for i in range(12)]
        result.append(dict(mode='all' if n%2 else 'efficient', system_pct=topology,
                           active=trace(a,active,owner=True), standby=trace(b,waiting,owner=False)))
    return result


if __name__ == '__main__':
    if not __debug__:
        raise ValueError('checks required')
    print(json.dumps(report(),indent=2,allow_nan=False))
