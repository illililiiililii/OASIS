"""Long differential LC test with generated noise, silence and transients only."""
from array import array
from hashlib import sha256
from pathlib import Path
from random import Random
import json
import sys
from time import monotonic

import av
from oasis50_compare import wrap
from oasis50_dll import Library


def signal(rate, frames):
    enc=av.CodecContext.create('aac','w')
    enc.sample_rate=48000
    enc.layout='stereo'
    enc.format='fltp'
    enc.bit_rate=rate
    enc.open()
    rng=Random(rate)
    for i in range(frames):
        frame=av.AudioFrame('fltp','stereo',1024)
        frame.sample_rate=48000
        for j,plane in enumerate(frame.planes):
            mode=(i//19+j)%5
            if mode==0:
                data=bytes(4096)
            elif mode==1:
                values=array('f',[0])*1024
                values[i%1024]=1 if i%2 else -1
                data=values.tobytes()
            else:
                bound=(0.002,0.4,1)[mode-2]
                data=array('f',(rng.uniform(-bound,bound) for _ in range(1024))).tobytes()
            plane.update(data)
        yield from enc.encode(frame)
    yield from enc.encode(None)


def compare(paths,count,overflow=False):
    if not __debug__ or len(paths)!=2 or not 128<=count<=32768:
        raise ValueError('two ARM images, 128..32768 frames per rate')
    old,new=map(Library,paths)
    start=monotonic()
    cases=((384000,True),) if overflow else ((128000,False),(256000,True),(320000,False))
    for rate,adts in cases:
        for lib in (old,new):
            assert lib.start(b'\x11\x90')==0
        rejected=False
        digest=sha256()
        peak=0
        active=0
        for n,p in enumerate(signal(rate,count),1):
            x=wrap(bytes(p)) if adts else bytes(p)
            peak=max(peak,len(x))
            if p.size>1536:
                if not overflow or len(x)>=4096:
                    raise ValueError(('outside contract',rate,n,peak))
                # Exercise the actual ARM export before its Python wrapper can reject.
                for lib in (old,new):
                    used=lib.call('used')
                    out=lib.buf+4096
                    guard=b'\xa5'*4096
                    lib.cpu.mem_write(out,guard)
                    lib.cpu.mem_write(lib.buf,x)
                    assert lib.call('step',lib.buf,len(x),1,out)&0xffffffff==0xfffffffd
                    assert lib.cpu.mem_read(out,4096)==guard and used==lib.call('used')
                    assert lib.stop()==0 and lib.call('used')==0
                    assert lib.start(b'\x11\x90')==0
                    assert lib.decode(first,True)==initial
                    rejected=True
                print(json.dumps(dict(rejected_at=n,peak=peak,clean_restart=True)))
                break
            a,b=old.decode(x,adts),new.decode(x,adts)
            if n==1:
                first,initial=x,a
            if a!=b:
                raise ValueError(('PCM mismatch',rate,n))
            active+=any(a)
            digest.update(b)
            # Both isolated ARM calls returned and PCM was checked. Reclaim
            # Unicorn translations without STOP/reset of either decoder.
            if n%4096==0:
                for dll in (old,new):
                    dll.cpu.ctl_flush_tb()
            if n%1024==0:
                print(json.dumps(dict(rate=rate,n=n,elapsed=round(monotonic()-start,2),
                                      used=new.call('used'),commit=new.committed)),flush=True)
        if overflow:
            assert rejected and n>1
        else:
            assert n==count+1 and active
        for lib in (old,new):
            assert lib.stop()==0 and lib.call('used')==0
        if overflow:
            continue
        print(json.dumps(dict(rate=rate,adts=adts,matched=n,peak_packet=peak,active=active,
                              pcm=digest.hexdigest(),high=new.high,peak=new.peak)),flush=True)
    for lib in (old,new):
        lib.detach()
        assert not lib.committed and not lib.reserved
    print(json.dumps(dict(detached=True,seconds=round(monotonic()-start,2))),flush=True)


if __name__=='__main__':
    overflow=sys.argv[1]=='--overflow'
    compare([Path(p) for p in sys.argv[2:]],512 if overflow else int(sys.argv[1]),overflow)
