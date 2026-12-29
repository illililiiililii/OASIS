"""Reconcile local, numeric-only A2DP repair evidence. No audio or endpoint names."""
from itertools import pairwise
import json
from statistics import median

from check91_session import meter, rows, ROOT
from oasis75_route import evidence
from oasis92_sink import FLOOR


def radio(n):
    def read(kind):
        path = ROOT.parent / 'astra92' / f'{kind}{n}.out'
        data = [json.loads(line) for line in path.read_bytes().splitlines()]
        assert all(0 < b['t']-a['t'] <= 2000 for a,b in pairwise(data))
        return data

    acl = read('acl')
    samples = read('sound')
    used, groups = set(), {}
    for row in samples:
        assert row['e'] == evidence(row)
        assert 0 <= row['endpoint'] <= 1 and 0 <= row['peak'] <= 1
        nearest = min(acl, key=lambda a: abs(row['t']-a['t']))
        if abs(row['t']-nearest['t']) > 750 or nearest['t'] in used:
            continue
        rate, tx, offload, links, flush = nearest['values']
        assert min(rate,tx) >= 0 and links == 1 and offload == flush == 0
        assert row['streams'] == 1
        used.add(nearest['t'])
        groups.setdefault(row['e'], []).append((rate,row['peak'],row['endpoint']))
    summary = {}
    for label, group in groups.items():
        rate, service, endpoint = zip(*group)
        summary[label] = dict(samples=len(group), median_radio_read_Bps=round(median(rate),1),
                              service_max=round(max(service),6), endpoint_max=round(max(endpoint),6),
                              endpoint_above_floor=sum(p>FLOOR for p in endpoint))
    return dict(unmatched=len(samples)-len(used), groups=summary)


def projection(trial):
    key = f'meter6-{trial}'
    data = rows(key)
    lo, hi = data[0]['t'],data[-1]['t']
    ticks, pictures, screen, taps = {}, {}, [], []
    for raw in (ROOT/'live6.out').read_bytes().splitlines():
        parts = raw.split()
        if not parts:
            continue
        if parts[0] == b'pictures91' and lo <= float(parts[1]) <= hi:
            assert int(parts[3]) == 1
            pictures[float(parts[1])] = int(parts[2])
        if parts[0] == b'live90' and lo <= float(parts[1]) <= hi:
            stamp = float(parts[1])
            ticks[stamp] = v = list(map(float,parts[1:]))
            assert len(v) == 18 and v[9:14] == [1,2,2,1,0] and v[17] == 0
            if stamp == hi:
                break
        if ticks and parts[0] == b'next-screen-ms':
            taps.append(int(parts[1]))
        if ticks and parts[0] == b'display90':
            screen.append([int(parts[2]),int(parts[3])])
        if ticks:
            assert parts[0] != b'A2DP91'
    assert all(0<b['elapsed']-a['elapsed']<2 for a,b in pairwise(data))
    for s in data:
        v = ticks[s['t']]
        assert s['boundary'] == data[0]['boundary']
        assert (v[2],v[4],pictures[v[0]]) == (s['touch'],s['lcd'],s['pictures'])
    assert all(0<b-a<6 and pictures[b]>=pictures[a] and ticks[b][4]>=ticks[a][4] for a,b in pairwise(ticks))
    span = hi-lo
    first,last = ticks[lo],ticks[hi]
    return dict(audio=meter(key), sample_span_s=round(data[-1]['elapsed']-data[0]['elapsed'],3),
                live_span_s=round(span,3), guest_speed=round((last[1]-first[1])/32768/span,4),
                cpu_core=round((last[8]-first[8])/span,4), pictures=pictures[hi]-pictures[lo],
                unique_lcd=int(last[4]-first[4]), pictures_by_poll=[pictures[b]-pictures[a] for a,b in pairwise(ticks)],
                touches=int(last[2]-first[2]),next_change_ms=taps, display_polls=screen,
                auth=2,prior_cleanup=1,new_cleanup=0,new_release=0,tls_rejected=0)


if __name__ == '__main__':
    if not __debug__:
        raise ValueError('checks required')
    result = dict(radio={n:radio(n) for n in (2,4,5)}, followup={n:projection(n) for n in (3,4)})
    print(json.dumps(result, indent=2, allow_nan=False))
