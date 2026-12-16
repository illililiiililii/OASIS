"""Compare current vs committed DISPC on in-memory fixtures; no WinCE/device."""
if not __debug__:
    raise RuntimeError('Differential checks require normal Python, not -O')
import importlib.util, json, random, subprocess, sys, time, types
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()))
old=types.ModuleType('oasis_display_baseline');exec(compile(subprocess.check_output(['git','show','c293342:tools/gd13my_display.py'],text=True,encoding='utf8'),'<baseline>','exec'),old.__dict__)
import gd13my_display as new
rng=random.Random(123)
def case(module,w,h,*,key=None,alpha=None,scaled=False,uniform=False,stub=False,view=False):
 front=0x84000000;rear=0x84010000;size=((h-1)<<16)|(w-1);sw,sh=(w//2,h//2) if scaled else (w,h);ps=((sh-1)<<16)|(sw-1)
 d=module.LcdDisplay();d.active=(front,0,size,0x0d,1,1);d.uyvy=((rear,0,size,0x17|(0x60 if scaled else 0),1,1,ps),);d.color_key=key;d.global_alpha=alpha
 data={front:bytearray((i*29+7)&255 for i in range(w*h*2)),rear:bytearray(([128,40,128,40]*(sw*sh//2)) if uniform else ((i*11+17)&255 for i in range(sw*sh*2)))}
 if stub:d.uyvy_converter=lambda src,x,y,stride:memoryview(bytes((src[0],40,90))*(x*y)) if view else bytes((src[0],40,90))*(x*y)
 else:d.uyvy_converter=module.uyvy_rgb_software
 def read(a,n):return data[a][:n]
 def contains(a,n):return a in data and n<=len(data[a])
 return d,data,read,contains
cases=[dict(w=4,h=2),dict(w=8,h=4,uniform=True),dict(w=8,h=4,key=0x1807),dict(w=8,h=4,alpha=(70,200)),dict(w=8,h=4,scaled=True),dict(w=8,h=4,stub=True,view=True)]
for cfg in cases:
 a,_,ar,ac=case(old,**cfg);b,_,br,bc=case(new,**cfg);x=a.capture_rgb(ar,ac);y=b.capture_rgb(br,bc);assert x==y,(cfg,x[0],y[0]);assert b.capture_rgb(br,bc)[1] is y[1]
def bench(mod):
 d,data,read,contains=case(mod,800,480,stub=True);start=time.perf_counter_ns()
 for i in range(8):data[0x84000000][0]=i;d.capture_rgb(read,contains)
 return (time.perf_counter_ns()-start)/1e6
runs=[{'before_ms':bench(old),'after_ms':bench(new)} for _ in range(3)]
def bench_native(mod):
 d,data,read,contains=case(mod,800,480,stub=True);d.uyvy_converter=None
 d.capture_rgb(read,contains);assert isinstance(d.uyvy_converter,mod.UyvyConverter);start=time.perf_counter_ns()
 for i in range(1,5):data[0x84000000][0]=i;report,frame=d.capture_rgb(read,contains)
 return (time.perf_counter_ns()-start)/1e6,frame
native=[]
for _ in range(3):
 before,b=bench_native(old);after,a=bench_native(new);assert a==b
 native.append({'before_ms':before,'after_ms':after})
print(json.dumps({'scope':'synthetic RAM; fake and PyAV converters; not real display FPS','cases':len(cases),'frames_per_run':8,'runs':runs,'native_converter_frames':4,'native_converter_runs':native},indent=2))
