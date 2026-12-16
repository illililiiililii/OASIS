"""Differential calibration detection benchmark using synthetic framebuffers."""
import hashlib,json,random,subprocess,sys,time,types
from pathlib import Path
if not __debug__:raise RuntimeError('normal Python required')
sys.path.insert(0,str(Path('tools').resolve()))
old=types.ModuleType('baseline_display');exec(compile(subprocess.check_output(['git','show','f0aef3a:tools/gd13my_display.py'],text=True,encoding='utf8'),'<baseline>','exec'),old.__dict__)
import gd13my_display as new
rng=random.Random(1337)
def setup(mod,padding,backdrop):
 stride=1600+padding; source=bytearray(b'\xff'*(stride*480)); key=0xf81f
 for y in range(18,82):
  for x in range(570,798):
   offset=y*stride+x*2;v=rng.randrange(65536);source[offset:offset+2]=v.to_bytes(2,'little')
 if backdrop:
  background=bytearray(b'\xff'*(stride*480));source[30*stride+600*2:30*stride+600*2+2]=key.to_bytes(2,'little');background[30*stride+600*2:30*stride+600*2+2]=b'\x13\x42';video=(1,800,480,stride,len(background))
 else:background=video=None
 obj=mod.LcdDisplay();obj._last_scanout=((1,800,480,stride,len(source)),source,video,background,key,[])
 return obj
cases=[]
for padding in (0,16):
 for back in (False,True):
  d=setup(old,padding,back);e=new.LcdDisplay();e._last_scanout=d._last_scanout; h=hashlib.sha256()
  for y in range(18,82):
   for x in range(570,798):h.update(old.RGB565[d.scanout_pixel(d._last_scanout,x,y)])
  digest=h.hexdigest();old.CALIBRATION_CONFIRM=new.CALIBRATION_CONFIRM=digest
  visited=set(old.CALIBRATION_POINTS);assert d.calibration_contact(visited)==e.calibration_contact(visited)==(400,230)
  old.CALIBRATION_CONFIRM=new.CALIBRATION_CONFIRM='0'*64;assert d.calibration_contact(visited)==e.calibration_contact(visited)==None
  cases.append((d,e,visited))
old.CALIBRATION_CONFIRM=new.CALIBRATION_CONFIRM='0'*64
def bench(obj,visited):
 start=time.perf_counter_ns()
 for _ in range(25):obj.calibration_contact(visited)
 return (time.perf_counter_ns()-start)/1e6
x,y,visited=cases[0];runs=[{'baseline_ms':bench(x,visited),'optimized_ms':bench(y,visited)} for _ in range(3)]
print(json.dumps({'scope':'synthetic calibration bitmap; no guest/device','cases':8,'calls_per_trial':25,'runs':runs},indent=2))
