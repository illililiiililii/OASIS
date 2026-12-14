"""Summarize validated software/GDI or DSP-request virtual CE sessions."""
import argparse
import json
from collections import Counter
from math import ceil
from pathlib import Path
from statistics import mean, median
from av13_report import report

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('mode', choices=('software','dsp'))
p.add_argument('roots',nargs='+',type=Path)
p.add_argument('--output',required=True,type=Path)
a=p.parse_args()
expected=ord('S' if a.mode=='software' else 'X')
runs=[]
reference=None
for root in a.roots:
    status=json.loads((root/'virtual-phone.json').read_bytes())
    if (status['stop']!='guest_stopped' or not status['mutual_tls'] or
        status['boot_clock_mhz']!=4.5 or status['usb_clock_mhz']!=16 or
        status['nominal_fps']!=15 or status['field_video_modes']!=[expected] or
        status['field_neon_states']!=[0] or status['field_log_incomplete_samples'] or
        status['field_log_malformed_lines']):
        raise ValueError('Wrong profile or incomplete log: '+str(root))
    cycle,=status['cycles']
    timing=cycle['frame_timing']
    if len(timing)<36 or len(timing)!=cycle['frames_sent'] or len(timing)!=cycle['frames_acked']:
        raise ValueError('Incomplete ACKs')
    prefix=timing[:36]
    hashes=[r['h264_sha256'] for r in prefix]
    if reference is None:
        reference=hashes
    elif reference!=hashes:
        raise ValueError('Input hash mismatch')
    wall=sorted(r['ack_ms'] for r in prefix)
    guest=sorted(r['guest_ticks']*1000/32768 for r in prefix)
    def stats(v):
        return dict(n=len(v),mean=mean(v),median=median(v),p95=v[ceil(.95*len(v))-1],maximum=v[-1])
    counts=Counter()
    events=[]
    totals=Counter()
    sample_keys={'perf_ms_frames','decode_calls_ms','bgra_gdi_ms','ddraw_submit_ok',
                 'display_dropped_suppressed','video_bytes_ack_ms','vid_init_try_ok',
                 'vid_decode_try_ok','vid_fail_sw_pictures','vid_return_ok_unknown'}
    min_free=None
    for line in (root/'field-diagnostics.log').read_text().splitlines():
        parts=line.split()
        if len(parts)!=4:
            raise ValueError('Malformed field line')
        _,key,x,y=parts
        if key in sample_keys:
            totals[key+'_a']+=int(x)
            totals[key+'_b']+=int(y)
        if key=='system_busy_ms_ram_free':
            min_free=int(y) if min_free is None else min(min_free,int(y))
        if key.startswith(('dsp_','vid_','trace_dsp','trace_fallback')):
            counts[key]+=1
            events.append(dict(event=key,a=int(x),b=int(y)))
    edges=report([json.loads(x) for x in (root/'virtual-phone.av13.jsonl').read_bytes().splitlines()])
    runs.append(dict(name=root.name, mode=a.mode, sent=cycle['frames_sent'],acked=cycle['frames_acked'],
                     ack_host_ms=stats(wall),ack_guest_ms=stats(guest),
                     stream_host_s=cycle['stream_wall_seconds'],
                     stream_host_cpu_s=cycle['stream_host_cpu_seconds'],
                     stream_guest_s=cycle['stream_guest_seconds'],
                     field_totals=totals,min_guest_free_bytes=min_free,
                     mutual_tls=status['mutual_tls'],stock_ui_restored=status['stock_ui_restored'],
                     rear=edges,dsp_event_counts=counts,dsp_events=events,
                     packets=[dict(index=i,sha256=r['h264_sha256'],host_ack_ms=r['ack_ms'],
                                   guest_ticks=r['guest_ticks']) for i,r in enumerate(prefix)]))
with a.output.open('x',encoding='utf-8') as f:
    json.dump(dict(scope='emulated WinCE, virtual phone; DSP requests do not prove hardware computation',runs=runs),f,indent=2)
    f.write('\n')
