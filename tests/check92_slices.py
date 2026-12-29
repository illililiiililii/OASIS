"""Offline FFmpeg slice workers. Never change the shipped PC decoder or the phone."""
from collections import Counter
import gc
from hashlib import sha256
import json
from statistics import median
from threading import get_ident
from time import perf_counter_ns,process_time_ns,sleep

import av
import psutil

from check92_packets import encoded_packets,confirm,THREADS
from host92_video import NAL,Planar,OUTPUT


class Slice(Planar):
    """Keep the same validation, ownership, one AU/one image and close semantics."""
    def __init__(self,n):
        if n not in (2,4):
            raise ValueError('invalid offline worker count')
        self.thread=get_ident()
        self.codec=av.CodecContext.create('h264','r')
        self.codec.thread_type='SLICE'
        self.codec.thread_count=n
        self.codec.options={'err_detect':'explode','max_pixels':'524288'}
        self.codec.open()
        assert self.codec.thread_count==n and self.codec.thread_type.name=='SLICE'
        assert not self.codec.options and self.codec.delay==0
        self.failed=False
        self.frames=0


def snapshot(p):
    m=p.memory_info()
    return dict(threads=p.num_threads(),handles=p.num_handles(),private=m.private,rss=m.rss)


def run_case(encoded,n,expected,p,cycles):
    durations=[]
    traces=[]
    active=0
    cpu=process_time_ns()
    start=perf_counter_ns()
    for trial in range(cycles):
        decoder=Planar() if n==1 else Slice(n)
        if not trial:
            active=p.num_threads()
        trace=[]
        for au in encoded:
            t=perf_counter_ns()
            frame=decoder.frame(au)
            durations.append(perf_counter_ns()-t)
            assert len(frame)==OUTPUT
            trace.append(sha256(frame).digest())
        assert decoder.frames==len(encoded)
        decoder.close()
        assert decoder.codec is None
        traces.append(sha256(b''.join(trace)).hexdigest())
        assert trace==expected
    wall_ms=(perf_counter_ns()-start)/1e6
    cpu_ms=(process_time_ns()-cpu)/1e6
    assert len(set(traces))==1
    durations.sort()
    gc.collect()
    sleep(.05)
    return dict(n=n,frames=len(durations),trace=traces[0],wall_ms=round(wall_ms,3),
                cpu_ms=round(cpu_ms,3),decode_ms=round(sum(durations)/1e6,3),
                p50_us=round(median(durations)/1e3,3),p95_us=round(durations[len(durations)*95//100]/1e3,3),
                active_threads=active,closed=snapshot(p))


def suite(slices,p):
    encoded=list(encoded_packets(slices))
    assert len(encoded)==42
    if slices==THREADS:
        confirm([(len(au),sha256(au).hexdigest()) for au in encoded])
    layout=Counter(sum(1 for h,_ in NAL.findall(au) if 1<=h[0]&31<=5) for au in encoded)
    assert layout=={slices:42}
    decoder=Planar()
    reference=[sha256(decoder.frame(au)).digest() for au in encoded]
    decoder.close()
    for n in (1,2,4):
        run_case(encoded,n,reference,p,1)
    before=snapshot(p)
    runs=[]
    for n in (1,2,4,4,2,1,4,1,2,2,1,4):
        runs.append(run_case(encoded,n,reference,p,10))
    assert len(set(r['trace'] for r in runs))==1
    totals={}
    for n in (1,2,4):
        group=[r for r in runs if r['n']==n]
        totals[n]={key:round(median(r[key] for r in group),3) for key in
                   ('p50_us','p95_us','decode_ms','wall_ms','cpu_ms','active_threads')}
    reclaim={key:[min(s),max(s)] for key in ('threads','handles','private','rss')
             for s in [[r['closed'][key] for r in runs]]}
    return dict(slices=slices,initial=before,closed_range=reclaim,final=snapshot(p),
                totals=totals,runs=runs)


if __name__=='__main__':
    p=psutil.Process()
    if not __debug__ or p.cpu_affinity()!=[8,9,10,11]:
        raise ValueError('private trial on the reserved cores only')
    print(json.dumps(dict(av=av.__version__,cases=[suite(n,p) for n in (1,THREADS)]),
                     indent=2,allow_nan=False))
