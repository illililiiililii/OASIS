"""Differential tests of the actual DSP advance loop, with synthetic core only."""
if not __debug__:
    raise RuntimeError('Differential checks require normal Python, not -O')
import ast, collections, ctypes, json, subprocess, time, types
from pathlib import Path
BASE=0x83c00000; SIZE=0x400000
class Lib:
 def __init__(self,start=0,stop=None,outbox=None,faults=None,reply_at=None):self.cycle=start;self.calls=0;self.steps=0;self.stop=stop;self.outbox=outbox;self.faults=faults;self.reply_at=reply_at
 def get_cycle(self,cpu):self.calls+=1;return self.cycle
 def get_pc(self,cpu):return BASE+0x100
 def step(self,cpu,n,count):
  self.cycle+=n;self.steps+=1
  if self.stop=='fault':self.faults.append('fault')
  if self.reply_at==self.steps:self.outbox.append(9)
  return 2 if self.stop=='undef' else 0

def build(src,start,stop=None,reply_at=None,guest=True):
 tree=ast.parse(src);fun=next(x for x in ast.walk(tree) if isinstance(x,ast.FunctionDef) and x.name=='advance');mod=ast.Module(body=[fun],type_ignores=[]);ast.fix_missing_locations(mod)
 outbox=[];faults=[];lib=Lib(start,stop,outbox,faults,reply_at);env={'BASE':BASE,'SIZE':SIZE,'lib':lib,'cpu':None,'tail':collections.deque(maxlen=12),'checkpoints':[],'count':ctypes.c_uint64(),'C':ctypes,'outbox':outbox,'faults':faults,'commands':[],'guest':object() if guest else None,'args':types.SimpleNamespace(follow=True),'ram':bytearray(0x808)}
 exec(compile(mod,'<advance>','exec'),env);return env
old=subprocess.check_output(['git','show','63fa96e:tools/oasis_stock_core.py'],text=True,encoding='utf-8');new=Path('tools/oasis_stock_core.py').read_text(encoding='utf-8')
cases=[(0,0,None,None,False),(0,5,None,None,False),(980000,981100,None,None,True),(980000,1000000,None,2,True),(980000,1000000,'fault',None,True),(980000,1000000,'undef',None,True)]
for start,until,stop,reply,guest in cases:
 a=build(old,start,stop,reply,guest);b=build(new,start,stop,reply,guest)
 ra=a['advance'](until);rb=b['advance'](until)
 assert (ra,a['lib'].cycle,a['lib'].steps,list(a['tail']),a['outbox'],a['faults'])==(rb,b['lib'].cycle,b['lib'].steps,list(b['tail']),b['outbox'],b['faults'])
def bench(src):
 e=build(src,980000);start=time.perf_counter_ns();reason=e['advance'](980000+512*10000);return {'ms':(time.perf_counter_ns()-start)/1e6,'cycle_reads':e['lib'].calls,'steps':e['lib'].steps,'reason':reason}
print(json.dumps({'scope':'synthetic advance-loop Python/ctypes boundary proxy; no guest/DSP, no video performance claim','differential_cases':len(cases),'trials':[{'before':bench(old),'after':bench(new)} for _ in range(3)]},indent=2))
