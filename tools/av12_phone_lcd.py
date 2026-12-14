"""Offline correlation of the rolling bench PNG samples and guest UART. No raw phone images."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re


def correlate(serial, samples, intervals):
    # Byte offsets are order evidence only. UART flushing and LCD sampling are asynchronous.
    events = list(re.finditer(rb'E0 03 95 (04|00) 00 0A 0A', serial))
    if not samples or any(e[1]==b'04' and e.start()<samples[0]['uart'] for e in events):
        raise ValueError('Missing samples or early reverse')
    events = [e for e in events if e.start()>=samples[0]['uart']]
    if len(events) != 2*len(intervals) or not intervals:
        raise ValueError('Unexpected reverse event count')
    if any(a['t'] >= b['t'] or a['uart'] > b['uart'] for a,b in zip(samples,samples[1:])):
        raise ValueError('Out-of-order samples')
    rows = []
    for i,(a,b,c,d) in enumerate(intervals):
        on,off = events[2*i:2*i+2]
        end = events[2*i+2].start() if i+1 < len(intervals) else len(serial)
        cutoff = intervals[i+1][0] if i+1 < len(intervals) else samples[-1]['t']+0.001
        if not (samples[0]['t'] < a <= b < c <= d < cutoff and
                on[1]==b'04' and off[1]==b'00'):
            raise ValueError('Unmatched reverse interval')
        def at(key,start=on.start(),stop=off.start()):
            pos = serial.find(key,start,stop)
            if pos < 0:
                raise ValueError(f'Missing {key!r} in interval {i}')
            return pos

        markers = dict(on=on.start(), yielded=at(b'i30 CE projection yielded'),
                       driver=at(b'ShowCameraInput REARVIEW_STATUS==> (1)'),
                       closed=at(b'FF10: closed'),off=off.start(),
                       resume=at(b'i30 CE projection resumed',off.start(),end),
                       new_decode=at(b'FF10: first 800x480',off.start(),end),
                       dd=at(b'FF10: DD accepted',off.start(),end))
        if not (markers['resume'] < markers['new_decode'] < markers['dd']):
            raise ValueError('Out-of-order decode restart')
        rear = [s for s in samples if b<s['t']<c and s['frame'] is not None
                and on.start()<s['uart']<=off.start()]
        if not rear:
            raise ValueError('No sampled rear frame')
        first = rear[0]
        second = next((s for s in rear if s['frame']!=first['frame'] and s['h']!=first['h']),None)
        if not second:
            raise ValueError('No distinct second rear frame')
        post = [s for s in samples if d<s['t']<cutoff and s['frame'] is None
                and markers['dd']<s['uart']<=end and not s.get('black',False)
                and s['h']!='dd812c5bb195b1f2cf5178f8a123d7f81f470dfcca1816882fe2acd52e4044a5']
        if len({s['h'] for s in post})<2:
            raise ValueError('No two distinct display updates after DD')
        rows.append(dict(uart_offsets=markers,host_button_s=[a,b,c,d],
                         first_sample_s=[round(first['t']-t,3) for t in (b,a)],
                         rear=[s['frame'] for s in (first,second)],
                         second_gap_s=round(second['t']-first['t'],3),
                         post_dd_changes=len(post)))
    return rows


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('serial',type=Path)
    p.add_argument('samples',type=Path)
    p.add_argument('--interval',type=float,nargs=4,action='append',required=True)
    args=p.parse_args()
    uart=args.serial.read_bytes()
    data=args.samples.read_bytes()
    rows=correlate(uart,[json.loads(line) for line in data.splitlines()],args.interval)
    print(json.dumps(dict(uart=sha256(uart).hexdigest(),samples=sha256(data).hexdigest(),
                          observations=rows),indent=2))
