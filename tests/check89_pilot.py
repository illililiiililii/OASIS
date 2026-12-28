"""Deterministic test signal and ACK-time LCD readout. Only a local composite peer."""
from array import array
from copy import copy
from hashlib import sha256
from math import sin,pi
from random import Random
from time import perf_counter_ns
import av
from oasis50_compare import wrap


def source(session):
    # Both streams contain the earlier tones. Opposite seeded noise cancels
    # in the mid channel. It never reaches an actual speaker or accessory.
    if session not in (36,37):
        raise ValueError('unknown synthetic stream')
    encode=av.CodecContext.create('aac','w')
    encode.sample_rate=48000
    encode.layout='stereo'
    encode.format='fltp'
    encode.bit_rate=192000
    encode.open()
    rng=Random(890000+session)
    for k in range(32):
        noise=[rng.uniform(-.30,.30) for _ in range(1024)]
        frame=av.AudioFrame('fltp','stereo',1024)
        for plane,hz,gain in zip(frame.planes,(441,885),(1,-1),strict=True):
            plane.update(array('f',(.35*sin(2*pi*hz*(k*1024+j)/48000)+gain*a for j,a in enumerate(noise))))
        frame.sample_rate=48000
        yield from (bytes(p) for p in encode.encode(frame))
    yield from (bytes(p) for p in encode.encode(None))


def clips(session):
    frames=[wrap(p) for p in source(session)]
    assert len(frames)==33 and max(map(len,frames))<2048
    return frames


def pin(clips):
    return sha256(b''.join(clips)).hexdigest()


def marker(frame,x):
    header=b'P6\n800 480\n255\n'
    if not frame or not frame.startswith(header) or len(frame)!=len(header)+800*480*3:
        return dict(ok=False,reason='no valid 800x480 scanout')
    hits=[]
    for y in (8,20,32,44,56):
        start=len(header)+y*2400
        green=frame[start+1:start+2400:3]
        # Compressed red test field. Y=235 vs 81 moves G from 0 to ~180.
        high=[i for i,v in enumerate(green) if v>90]
        hits.append([high[0],high[-1],len(high)] if high else [])
    return dict(ok=hits==[[],[x,x+63,64],[x,x+63,64],[x,x+63,64],[]],x=x,
                hits=hits,sha256=sha256(frame).hexdigest())


def snap(machine,seq):
    start=perf_counter_ns()
    t=machine.clock_ticks()
    display=copy(machine.display)
    display._last_scanout=None
    display._snapshot_reader=None
    display.uyvy_converter=None
    _,frame=display.capture_rgb(machine.cpu.mem_read,machine.contains_ram)
    result=marker(frame,((seq-1)*11)%736)
    # PC-only synthetic Home trials. Preserve the first failed observation
    # exactly as sampled. No extra display read or file I/O in the ACK path.
    if seq==1 and frame and result['ok'] and getattr(machine,'retain_first89',False):
        machine.first_frame89=bytes(frame)
    if (not result['ok'] and frame and getattr(machine,'retain_bad89',False) and
            getattr(machine,'bad_frame89',None) is None):
        machine.bad_frame89=(seq,bytes(frame))
    assert t==machine.clock_ticks()
    result.update(n=seq,tick=t,ns=perf_counter_ns()-start)
    return result
