"""Compare first 36 byte-identical virtual-phone packets across all tested modes."""
import argparse
import csv
import json
from pathlib import Path

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('direct',type=Path)
p.add_argument('gdi',type=Path)
p.add_argument('dsp',type=Path)
p.add_argument('--output',required=True,type=Path)
a=p.parse_args()
groups=[json.loads(x.read_bytes())['runs'] for x in (a.direct,a.gdi,a.dsp)]
reference=[x['sha256'] for x in groups[0][0]['packets']]
fields=['run','mode','n','host_mean_ms','host_median_ms','host_p95_ms','host_max_ms',
        'guest_mean_ms','host_cpu_s','host_stream_s','guest_free_bytes','guest_rendered_total',
        'guest_dropped_total','ack_total']
with a.output.open('x',encoding='utf-8',newline='') as f:
    w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
    for group in groups:
        for row in group:
            if [x['sha256'] for x in row['packets']]!=reference:
                raise ValueError('Input mismatch: '+str(row.get('run',row.get('name'))))
            h=row['ack_host_ms'];g=row['ack_guest_ms']
            s=row.get('summary'); other=row.get('field_totals')
            w.writerow(dict(run=row.get('run',row.get('name')),mode=s['mode'] if s else row['mode'],n=h['n'],
                host_mean_ms=h['mean'],host_median_ms=h['median'],host_p95_ms=h['p95'],host_max_ms=h['maximum'],
                guest_mean_ms=g['mean'],host_cpu_s=s['stream_host_cpu_s'] if s else row['stream_host_cpu_s'],
                host_stream_s=s['stream_host_s'] if s else row['stream_host_s'],
                guest_free_bytes=s['min_guest_free'] if s else row['min_guest_free_bytes'],
                guest_rendered_total=other.get('perf_ms_frames_b',''),
                guest_dropped_total=other.get('display_dropped_suppressed_a',''),
                ack_total=s['inputs'] if s else row['acked']))
