"""Summarize a local OASIS live JSONL without copying phone data."""
import argparse, json, statistics, hashlib
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('log',type=Path);a=p.parse_args();raw=a.log.read_bytes();rows=[]
for line in raw.splitlines():
 try:x=json.loads(line)
 except (ValueError,UnicodeError):continue
 if x.get('event')=='ack' and isinstance(x.get('host_dsp_ns'),int):rows.append(x)
if len(rows)<2:raise ValueError('need at least two ACK samples')
x,y=rows[0],rows[-1];dt=y['t']-x['t'];assert dt>0
v=sorted(r['host_dsp_ns']/1e6 for r in rows)
print(json.dumps({'scope':'ACK records only; host_dsp_ns is sum of calls associated with each recorded ACK; not independent display FPS','source_sha256':hashlib.sha256(raw).hexdigest(),'sample_count':len(rows),'host_elapsed_s':dt,'tagged_dsp_seconds_after_first_ack':sum(r['host_dsp_ns'] for r in rows[1:])/1e9,'tagged_dsp_seconds_per_host_second':sum(r['host_dsp_ns'] for r in rows[1:])/1e9/dt,'ack_per_s':(len(rows)-1)/dt,'host_dsp_ms':{'mean':statistics.mean(v),'median':statistics.median(v),'p95_nearest_rank':v[(95*len(v)+99)//100-1],'max':v[-1]},'guest_virtual_clock_s_per_host_s':((y['ticks']-x['ticks'])/32768)/dt,'host_process_cpu_s_per_host_s':(y['cpu']-x['cpu'])/dt,'host_peak_sample_rss_bytes':max(r['rss'] for r in rows)},indent=2))
