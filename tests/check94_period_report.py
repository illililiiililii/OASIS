"""Reconcile subsecond PC meter observations with the unchanged five-second CE records."""
from collections import Counter
from itertools import pairwise
import json
from statistics import median

from check92_pair import ledger,WORK


NAMES=('bt','ce','device','bt_out','ce_out','both_out')


def inspect(row):
    bits=row['states']
    assert row['n']==len(bits)==20 and all(type(b) is int and 0<=b<8 for b in bits)
    expected=[sum(x&mask==mask for x in bits) for mask in (1,2,4,5,6,7)]
    assert all(type(row[k]) is int for k in NAMES)
    assert expected==[row[k] for k in NAMES]
    spans=row['spacing_us']
    assert len(spans)==19 and min(spans)>0 and row['read_us']>=0
    elapsed=(row['end']-row['begin'])*1e6
    assert elapsed>0 and -10012<=elapsed-sum(spans)<=row['read_us']+10012


def calculate(header,rows,source):
    if not __debug__:
        raise ValueError('checks required')
    assert 0<header['minimum_100ns']<=header['default_100ns']<=1_000_000
    assert header['delay']==max(.01,header['default_100ns']/10_000_000)
    assert len(rows)>1
    totals=Counter()
    spacing=[]
    gaps=[]
    instants={}
    for r in rows:
        inspect(r)
        raw=source[r['t']]
        assert raw[9:14]==[1,1,1,0,0]
        assert (raw[2],raw[4])==(r['touch'],r['lcd'])
        totals.update({k:r[k] for k in NAMES})
        spacing.extend(r['spacing_us'])
        for key in NAMES:
            if r[key]:
                instants.setdefault(key,[]).append((r['begin'],r['end']))
    for x,y in pairwise(rows):
        assert y['begin']>=x['end'] and y['t']>=x['t']
        assert y['lcd']>=x['lcd'] and y['video']>=x['video'] and y['touch']>=x['touch']
        gaps.append(round((y['begin']-x['end'])*1e6))
    return dict(period=header,readings=20*len(rows),totals=dict(totals),
                seconds=round(rows[-1]['end']-rows[0]['begin'],3),
                spacing_median_us=median(spacing),spacing_max_us=max(spacing),batch_gap_max_us=max(gaps),
                worst_read_us=max(r['read_us'] for r in rows),
                active_spans_s={k:round(v[-1][1]-v[0][0],3) for k,v in instants.items()},
                guest=[rows[0]['t'],rows[-1]['t']],video_delta=rows[-1]['video']-rows[0]['video'],
                lcd_delta=rows[-1]['lcd']-rows[0]['lcd'],acoustic_measurement=False)


def read(n,guest):
    if not __debug__ or not n.isdecimal() or not guest.isdecimal():
        raise ValueError('numbered trials only')
    stem=WORK/('periods'+n)
    assert not stem.with_suffix('.err').stat().st_size
    header,*rows=map(json.loads,stem.with_suffix('.out').read_bytes().splitlines())
    return calculate(header,rows,ledger(guest))


if __name__=='__main__':
    import sys
    print(json.dumps(read(*sys.argv[1:]),indent=2,allow_nan=False))
