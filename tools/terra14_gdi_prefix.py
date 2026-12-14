"""Summarize GDI field intervals before reverse when each contains exactly one picture."""
import argparse
import json
from math import ceil
from pathlib import Path
from statistics import mean, median

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('roots',nargs='+',type=Path)
p.add_argument('--output',required=True,type=Path)
a=p.parse_args()
out=[]
for root in a.roots:
    status=json.loads((root/'virtual-phone.json').read_bytes())
    samples=[]
    for line in (root/'field-diagnostics.log').read_text().splitlines():
        tick,key,x,y=line.split()
        if key=='perf_ms_frames': samples.append({'tick':int(tick)})
        if samples: samples[-1][key]=[int(x),int(y)]
    first=samples[:36]
    if (len(first)!=36 or any(s['perf_ms_frames'][1]!=1 or s['display_dropped_suppressed']!=[0,0]
                              or s['ddraw_submit_ok']!=[0,0] for s in first)
        or first[-1]['tick'] >= status['camera_sent_tick']*1000/32768):
        raise ValueError('Field prefix is not 36 separate GDI picture intervals before reverse')
    def stats(values):
        v=sorted(values)
        return dict(mean=mean(v),median=median(v),p95=v[ceil(len(v)*.95)-1],maximum=v[-1])
    out.append(dict(run=root.name,intervals=first,
                    decode_guest_ms=stats([s['decode_calls_ms'][1] for s in first]),
                    bgra_guest_ms=stats([s['bgra_gdi_ms'][0] for s in first]),
                    gdi_guest_ms=stats([s['bgra_gdi_ms'][1] for s in first])))
with a.output.open('x',encoding='utf-8') as f:
    json.dump(dict(scope='guest field intervals; one picture each, before reverse; not physical scanout',runs=out),f,indent=2)
    f.write('\n')
