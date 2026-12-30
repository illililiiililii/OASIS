"""A/B decode throughput and exact bytes. No phone or firmware files."""
from hashlib import sha256
import json
from statistics import median
from unittest.mock import patch

import av
import psutil
from check92_packets import encoded_packets,confirm,THREADS
from check92_slices import run_case,snapshot
from planes96 import Planar,Planes


def bench():
    p=psutil.Process()
    if not __debug__ or p.cpu_affinity()!=[8,9,10,11]:
        raise ValueError('isolated trial required')
    encoded=list(encoded_packets(THREADS))
    assert len(encoded)==42
    confirm([(len(x),sha256(x).hexdigest()) for x in encoded])
    a,b=Planar(),Planes()
    expected=[]
    for packet in encoded:
        y,z=a.frame(packet),b.frame(packet)
        assert type(z) is bytes and y==z
        expected.append(sha256(y).digest())
    a.close()
    b.close()
    del a,b,y,z
    before=snapshot(p)
    trials=[]
    for cls in (Planar,Planes,Planes,Planar,Planes,Planar,Planar,Planes):
        if psutil.virtual_memory().available<3500*1024**2:
            raise RuntimeError('memory hold')
        with patch('check92_slices.Planar',cls):
            row=run_case(encoded,1,expected,p,10)
        trials.append(dict(copy=cls.__name__,**row))
    summary={}
    for cls in (Planar,Planes):
        group=[t for t in trials if t['copy']==cls.__name__]
        summary[cls.__name__]={k:round(median(t[k] for t in group),3)
                               for k in ('decode_ms','wall_ms','cpu_ms','p50_us','p95_us')}
    return dict(av=av.__version__,initial=before,trials=trials,median=summary,final=snapshot(p))


if __name__=='__main__':
    print(json.dumps(bench(),allow_nan=False))
