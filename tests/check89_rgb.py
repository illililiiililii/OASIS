"""Differential LCD test, including exact 800x480 .061 key, all colors and partial writes."""
from array import array
from copy import copy
from hashlib import sha256
from random import Random
from statistics import median
from time import perf_counter_ns,thread_time_ns
import json
from gd13my_display import LcdDisplay,UYVY422
from oasis89_rgb import Native89
from check85_front import stock85

def plane(address,w,h,padding=0):
    return (address,0,(w-1)|((h-1)<<16),13,1+padding,1)


def video(addr,x,y,w,h,sw,sh,pad=0):
    return (addr,x|(y<<16),(w-1)|((h-1)<<16),1|(UYVY422<<1)|96,pad+1,1,(sw-1)|((sh-1)<<16))


def capture(d,mem):
    d._last_scanout=None
    return d.capture_rgb(lambda p,n:mem[p][:n],lambda p,n:p in mem and len(mem[p])>=n)


def test(native):
    rng=Random(890)
    count=0
    def compare(d,mem):
        nonlocal count
        other=copy(d)
        other._native89=native
        other.uyvy_converter=None
        a=capture(d,mem)
        b=capture(other,mem)
        assert a==b and a[1],(count,d.global_alpha,d.color_key,d.active)
        # Detached snapshots stay immutable, even after further writes.
        assert other.capture_rgb(lambda p,n:mem[p][:n],lambda p,n:True)==a
        count+=1
    g=LcdDisplay()
    g.active=plane(10,256,256)
    compare(g,{10:array('H',range(65536)).tobytes()})
    for w,h in [(1,1),(19,15),(96,48)]:
        mem={10:bytearray(rng.randbytes((w*2+3)*h)),20:rng.randbytes((w*2+1)*h),
             30:rng.randbytes(50*16),40:rng.randbytes(40*20)}
        mem[10][:2]=b'\x18\xf8'
        g.active=plane(10,w,h,3)
        for key in (None,0xf818,0):
            for backdrop in (None,plane(20,w,h,1)):
                for alpha in (None,(255,255),(0,0),(128,64),(0,255),(255,127),(64,255)):
                    g.color_key,g.global_alpha,g.video=key,alpha,backdrop
                    g.uyvy=()
                    compare(g,mem)
                    if w>1:
                        g.uyvy=(video(30,1,1,w-1,h-1,24,16,2),video(40,0,0,w,h,20,20))
                        compare(g,mem)
    for v in (bytes(48),b'\x18\xf8'*24):
        g=LcdDisplay()
        g.active=plane(1,6,4)
        compare(g,{1:v})
    return count


def benchmark(native):
    stock=stock85()
    def pack(b):
        return b''.join(b[i:i+1600]+bytes(1600) for i in range(0,len(b),1600))
    rng=Random(89)
    cam=rng.randbytes(1440*476)
    cases={'map':(pack(rng.randbytes(768000)),None),
           'blank':(pack(bytes(768000)),cam),'partial':(pack(stock[:576000]+bytes(192000)),cam),
           'camera':(pack(stock),cam)}
    result={}
    for name,(primary,video_data) in cases.items():
        g=LcdDisplay()
        g.active=plane(1,800,480,1600)
        g.color_key=0xf818
        g.global_alpha=(255,255)
        if video_data:
            g.uyvy=((0,)*7,video(2,0,0,800,480,700,476,40))
        other=copy(g)
        other._native89=native
        mem={1:primary,2:video_data}
        a=capture(g,mem)
        assert a==capture(other,mem)
        times=[[],[]]
        wall=[[],[]]
        for i in range(10):
            for k in ((0,1) if i%2==0 else (1,0)):
                d=(g,other)[k]
                p=thread_time_ns()
                t=perf_counter_ns()
                for _ in range(6):
                    assert capture(d,mem)==a
                wall[k].append((perf_counter_ns()-t)/6000000)
                times[k].append((thread_time_ns()-p)/6000000)
        result[name]=dict(baseline_ms=round(median(wall[0]),4),native_ms=round(median(wall[1]),4),
                          cpu_ms=[round(median(q),4) for q in times],sha256=sha256(a[1]).hexdigest())
    return result


if __name__=='__main__':
    if not __debug__: raise RuntimeError('enable checks')
    lib=Native89()
    print(json.dumps(dict(coverage=test(lib),frames=benchmark(lib)),indent=2))
