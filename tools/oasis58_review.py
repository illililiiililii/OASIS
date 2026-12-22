"""Summarize only counters; do not export screenshots or packet payloads."""
import ast
import json
from pathlib import Path
import sys

from oasis57_review import video_balance


def primary_only(rows):
    """Attribution only. This is NOT authorization to pass an unknown FM picture."""
    out = []
    for prev,cur in zip(rows,rows[1:]):
        if cur['event']!='unverified-transition':
            continue
        same = (prev['event']=='layers' and cur['owner']=='fm' and cur['planes']==0
                and prev['ticks']==cur['ticks'] and prev['pictures']==cur['pictures']
                and prev['primary'] and prev['primary']==prev['lcd'])
        out.append(dict(seq=cur['seq'],primary_only=bool(same)))
    return out


def review(path):
    rows = [json.loads(line) for line in (path/'events.jsonl').read_text().splitlines()]
    lines = path.with_suffix('.log').read_text(encoding='utf-8',errors='replace').splitlines()
    def field(name):
        return ast.literal_eval(next(line[len(name):] for line in lines if line.startswith(name)))
    events = field('timeline50 ')
    if len(events)>=4096:
        raise ValueError('timeline may have wrapped, no per-stream credit proof')
    stats = field('stats58 ')
    streams, _ = video_balance(events)
    pictures = [r for r in rows if r['event']=='ack']
    samples = [r for r in rows if r['event']=='progress58' and r.get('video')]
    gaps = []
    for a,b in zip(samples,samples[1:]):
        if b['media'][0]!=a['media'][0] or b['media'][2]<=a['media'][2]:
            continue
        gaps.append(dict(ms=round(1000*(b['t']-a['t'])),ticks=b['ticks']-a['ticks'],
            aac=b['media'][2]-a['media'][2],wave=b['media'][4]-a['media'][4],
            complete=b['wire'][0]-a['wire'][0],fragments=b['video'][0]-a['video'][0],
            partial=[a['video'][1],b['video'][1]],out=b['video'][2]-a['video'][2],
            invalid=bool(a['wire'][4] or b['wire'][4] or b['video'][3])))
    if rows[-1]['event']!='end':
        raise ValueError('incomplete run')
    return dict(trial=path.name,auth=sum(r['event']=='authenticated' for r in rows),
        starts=[r['decoder'] for r in rows if r['event']=='start58'],
        streams=streams,counts=stats,gaps=gaps,
        unknown=primary_only(rows),
        transition=[r['event'] for r in rows if r['event'].endswith('transition')],
        dsp_lcd=sum(r['lcd']['visible'] for r in pictures),
        last=rows[-1])


if __name__=='__main__':
    print(json.dumps([review(Path(arg)) for arg in sys.argv[1:]],indent=2))
