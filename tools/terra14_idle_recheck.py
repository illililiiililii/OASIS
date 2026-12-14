"""Recheck original USB-wait reverse timestamps without exporting screenshots or serial data."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('events',type=Path)
p.add_argument('samples',type=Path)
p.add_argument('--output',required=True,type=Path)
a=p.parse_args()
events_raw=a.events.read_bytes()
samples_raw=a.samples.read_bytes()
events=[json.loads(x) for x in events_raw.splitlines()]
samples=[json.loads(x) for x in samples_raw.splitlines()]
frame=next(x for x in samples if x.get('frame') is not None)
starts=[i for i,x in enumerate(events) if x['event']=='on' and x['t']<=frame['t']]
if not starts:
    raise ValueError('No preceding reverse event')
i=starts[-1]
on=events[i]
if on['rate']!=64000000 or frame['t']-on['t']>30:
    raise ValueError('Unexpected USB-clock interval')
end=next((j for j in range(i+1,len(events)) if events[j]['event']=='off'),len(events))
interval=events[i:end]
out=[]
for row in interval:
    if row['event'] in ('rx_on','sys','av','check','open','init','signal','overlay','show','capture','lcd','yield'):
        out.append(dict(event=row['event'],host_ms=round((row['t']-on['t'])*1000,3),
                        guest_ms=round((row['ticks']-on['ticks'])*1000/32768,3),
                        cpu_ms=round((row['cpu']-on['cpu'])*1000,3),
                        read_bytes=row['read']-on['read']))
result=dict(scope='existing Astra virtual WinCE, USB waiting, host samples; not physical head unit',
            events_sha256=sha256(events_raw).hexdigest(),samples_sha256=sha256(samples_raw).hexdigest(),
            virtual_units_per_second=on['rate'],
            first_screenshot_host_ms=round((frame['t']-on['t'])*1000,3),
            first_screenshot_frame=frame['frame'],timeline=out)
with a.output.open('x',encoding='utf-8') as f:
    json.dump(result,f,indent=2)
    f.write('\n')
