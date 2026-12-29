"""Aggregate only nonidentifying measurements for the manual Samsung BT desktop."""
from pathlib import Path
from itertools import groupby
from collections import Counter
import json

from oasis75_route import evidence

ROOT = Path(__file__).resolve().parents[2] / 'Workspace' / 'astra90'


def report():
    if not __debug__:
        raise ValueError('checks required')
    def load(n):
        return list(map(json.loads, (ROOT / f'meter91-{n}.out').read_bytes().splitlines()))
    old, first, retry = load(1), load(3), load(4)
    assert len(old) == len(first) == 68 and len(retry) == 125
    for block in (old, first, retry):
        assert all(0 < b['wall']-a['wall'] < 2 for a,b in zip(block,block[1:]))
        assert all(x['android']['music_route'] == ['a2dp'] for x in block)
    # The old parser could not read Samsung MultiFocusStack. Never award
    # retrospective focus. Compare player and amplitude separately.
    def audio(rows):
        return dict(samples=len(rows), media=sum(bool(r['android']['players']['media']) for r in rows),
                    peak=round(max(r['peak'] for r in rows), 6),
                    signal=sum(r['above_90dbfs'] >= 2 for r in rows))
    assert audio(old)['media'] == 2 and audio(old)['signal'] == 0
    assert audio(first)['signal'] and not any(r['android']['players']['media'] for r in first[-3:])
    assert all(evidence(r) == r['e'] for r in retry)
    runs = [(k,list(it)) for k,it in groupby(retry, key=evidence)]
    assert [k for k,_ in runs] == ['inactive','quiet','concurrent']
    ok = runs[-1][1]
    assert all(r['auth'] == 1 and r['released'] == 0 for r in retry)
    assert all(r['peak'] <= 1 and r['above_90dbfs'] >= 2 and r['streams'] for r in ok)
    start, end = ok[0], ok[-1]
    assert end['wall']-start['wall'] > 98
    times = {r['t'] for r in ok}
    rows = []
    for line in (ROOT/'live4.out').read_bytes().splitlines():
        if not line.startswith(b'live90 '):
            continue
        pieces=line.split()
        if float(pieces[1]) > end['t']:
            break
        if float(pieces[1]) in times:
            assert len(pieces)==19
            rows.append(list(map(float,pieces[1:])))
    assert len(rows)==len(times) and all(r[9:14]==[1,1,1,0,0] for r in rows)
    index={r[0]:r for r in rows}
    assert all((r['touch'],r['lcd'])==(index[r['t']][2],index[r['t']][4]) for r in ok)
    slices=[(b[0]-a[0],int(b[4]-a[4])) for a,b in zip(rows,rows[1:])]
    assert all(0 < t < 6 and n >= 0 for t,n in slices)
    elapsed = end['t']-start['t']
    changed = end['lcd']-start['lcd']
    return dict(previous=audio(old), local_start_and_pause=audio(first), aa_resume=audio(retry),
                consecutive=len(ok), seconds=round(end['wall']-start['wall'],3),
                max_sample_gap=round(max(b['wall']-a['wall'] for a,b in zip(ok,ok[1:])),3),
                lcd_elapsed=round(elapsed,3), changed=changed, changed_fps=round(changed/elapsed,3),
                lcd_deltas=[n for _,n in slices], input_counts=list(dict.fromkeys(x['touch'] for x in ok)),
                guest_speed=round((rows[-1][1]-rows[0][1])/32768/elapsed,4),
                focus_counts=dict(Counter(evidence(r) for r in retry)),
                auth=int(rows[-1][10]), release=int(rows[-1][12]), rejection=int(rows[-1][13]))


if __name__=='__main__':
    print(json.dumps(report(),indent=2))
