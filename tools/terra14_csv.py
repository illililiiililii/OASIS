"""Produce a compact mode-comparison table from terra14_summary JSON."""
import argparse
import csv
import json
from pathlib import Path

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('input',type=Path)
p.add_argument('--output',type=Path,required=True)
a=p.parse_args()
data=json.loads(a.input.read_text(encoding='utf-8-sig'))
fields=['run','mode','samples','ack_host_mean_ms','ack_host_median_ms','ack_host_p95_ms',
        'ack_host_max_ms','ack_guest_mean_ms','decode_guest_ms','copy_guest_ms','send_guest_ms',
        'ack_send_guest_ms','stream_host_s','stream_host_cpu_s','stream_guest_s','acks_per_host_s',
        'minimum_guest_free_bytes','dd_accepted','dd_submitted','first_rear_host_ms','first_rear_guest_ms']
with a.output.open('x',encoding='utf-8',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader()
    for r in data['runs']:
        s=r['summary'];cost=s['initial_36_ms'];rear=s['rear_lcd'][0]
        writer.writerow(dict(run=r['run'],mode=s['mode'],samples=r['ack_host_ms']['n'],
            ack_host_mean_ms=r['ack_host_ms']['mean'],ack_host_median_ms=r['ack_host_ms']['median'],
            ack_host_p95_ms=r['ack_host_ms']['p95'],ack_host_max_ms=r['ack_host_ms']['maximum'],
            ack_guest_mean_ms=r['ack_guest_ms']['mean'],decode_guest_ms=cost['decode'],
            copy_guest_ms=cost['copy'],send_guest_ms=cost['send'],ack_send_guest_ms=cost['ack'],
            stream_host_s=s['stream_host_s'],stream_host_cpu_s=s['stream_host_cpu_s'],
            stream_guest_s=s['stream_guest_s'],acks_per_host_s=s['ack_per_host_s'],
            minimum_guest_free_bytes=s['min_guest_free'],dd_accepted=s['dd_pass'],dd_submitted=s['dd_attempt'],
            first_rear_host_ms=rear['host_ms'],first_rear_guest_ms=rear['guest_ms']))
