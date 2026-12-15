"""OASIS private lab summary. Emit aggregate pipeline counters, never raw UART."""
import re
import json
from pathlib import Path
import sys
from collections import Counter

COUNTERS=('perf_ms_frames decode_calls_ms rx_waits_ms tls_chunks_ms plain_copy_bytes_ms '
          'aap_messages_ms video_bytes_ack_ms ddraw_copy_send_ms bgra_gdi_ms '
          'display_dropped_suppressed system_busy_ms_ram_free rx_calls_bytes ddraw_submit_ok pcm_rx_queued_bytes mic_sent_bytes_acks').split()
TOKEN=re.compile(rb'(?<![0-9])([0-9]{1,10}) ('+b'|'.join(k.encode() for k in COUNTERS)+
                 rb') ([0-9]{1,10}) ([0-9]{1,10})[\r\n]')
def summarize(raw):
    samples=[]
    incomplete=0
    current={}
    for match in TOKEN.finditer(raw):
        when,label,x,y=match.groups()
        key=label.decode()
        if key=='perf_ms_frames':
            incomplete+=bool(current)
            tick=int(when)
            current={key:(int(x),int(y))}
        elif current:
            if key in current or int(when)!=tick:
                raise ValueError('mixed intervals')
            current[key]=(int(x),int(y))
        if len(current)==len(COUNTERS):
            samples.append(current)
            current={}
    acc={}
    for key in COUNTERS:
        if key!='system_busy_ms_ram_free':
            acc[key]=[sum(s[key][i] for s in samples) for i in range(2)]
    acc['intervals']=len(samples)
    acc['incomplete']=incomplete+int(bool(current))
    if samples:
        acc['min_free']=min(s['system_busy_ms_ram_free'][1] for s in samples)
        acc['cpu_unknown']=sum(s['system_busy_ms_ram_free'][0]==0xffffffff for s in samples)
        acc['busy_known_ms']=sum(s['system_busy_ms_ram_free'][0] for s in samples if s['system_busy_ms_ram_free'][0]!=0xffffffff)
    return acc

def bench(folder,usb=None):
    def one(ext):
        f,=folder.glob('*.'+ext)
        return f
    result=summarize(one('serial.log').read_bytes())
    trace=[json.loads(s) for s in one('boot16.jsonl').read_bytes().splitlines() if s.endswith(b'}')]
    result['events']=dict(Counter(s['event'] for s in trace))
    result['touch']=[]
    trial=None
    for m in trace:
        k=m['event']
        if k=='OASIS17 DOWN sent':
            trial=None
        if k=='OASIS17 UP sent':
            trial=m
            result['touch'].append({})
        elif trial and k in ('OASIS17 packet','OASIS17 DD copy','OASIS17 DD accepted','OASIS17 ACK sent'):
            result['touch'][-1].setdefault(k,dict(host_ms=round((m['t']-trial['t'])*1000,2),
                                                 guest_ms=round((m['ticks']-trial['ticks'])*1000/32768,2)))
        elif k in ('i30 CE projection yielded','FF10: closed'):
            trial=None
    if usb is None:
        usb=one('usb-host.log').read_bytes()
    result['protected_video_units']=usb.count(b'OASIS17 RX ')
    result['invalid_meter']=usb.count(b'OASIS17 invalid')
    return result

if __name__=='__main__':
    print(json.dumps(bench(Path(sys.argv[1])),indent=2))
