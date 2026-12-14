"""Correlate virtual-phone ACKs with sampled emulated LCD hashes, not real scanout."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter, process_time, monotonic
import av13_virtual
from av9_lcd import lcd_pixels

out=None
original_ack=av13_virtual.v.StreamingPhone.video_ack

def log(row):
    with out.open('a',encoding='ascii') as f:
        print(json.dumps(row),file=f)

def ack(phone):
    if phone.in_flight is None:
        raise ValueError('Missing in-flight frame')
    started,ticks,size,key,digest=phone.in_flight
    log(dict(event='ack',frame=phone.sent,sha256=digest,send_host=started,send_ticks=ticks,
             ack_host=perf_counter(),ack_monotonic=monotonic(),ack_ticks=phone.clock(),bytes=size,keyframe=key))
    return original_ack(phone)

def marker_candidate(image):
    differences=[]
    for x in range(800):
        a=image.getpixel((x,24)); b=image.getpixel((x,80))
        differences.append(sum(abs(i-j) for i,j in zip(a,b)))
    prefix=[0]
    for value in differences:
        prefix.append(prefix[-1]+value)
    return max((prefix[i+64]-prefix[i],i) for i in range(737))

class SampledLCD(av13_virtual.VirtualTiming):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.terra14_next=0
        self.terra14_count=0

    def publish_frame(self):
        super().publish_frame()
        now=perf_counter()
        if (b'i30 CE projection frame presented.' not in self.uart.output or
            now<self.terra14_next or self.terra14_count>=500):
            return
        self.terra14_next=now+0.1
        info,pixels=self.display.capture_rgb(self.cpu.mem_read,self.contains_ram)
        if pixels is None or (info['width'],info['height'])!=(800,480):
            return
        # This is only a candidate in the synthetic moving-marker fixture.
        # Its position must be checked against decoded ground truth; a menu,
        # overlay, clipping or scaling can produce unrelated maxima.
        image=lcd_pixels((800,480),pixels).convert('RGB')
        score,x=marker_candidate(image)
        self.terra14_count+=1
        log(dict(event='lcd_sample',host=perf_counter(),cpu=process_time(),ticks=self.clock_ticks(),
                 reverse=self.active13,sha256=sha256(pixels).hexdigest(),
                 marker_candidate_x=x,marker_contrast_score=score))

def install(name):
    global out
    if not name.isascii() or not name.isalnum():
        raise ValueError('Expected a new alphanumeric run name')
    out=av13_virtual.WORK/'accel10/av13'/name/'terra14-lcd.jsonl'
    if out.exists():
        raise ValueError('Expected new LCD log')
    av13_virtual.v.StreamingPhone.video_ack=ack
    av13_virtual.VirtualTiming=SampledLCD

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('name')
    a=p.parse_args()
    install(a.name)
    raise SystemExit(av13_virtual.main('planar',a.name))
