"""Low-load differential microbenchmark for DSP MMIO trace cap; no DSP/device."""
if not __debug__:
    raise RuntimeError('Differential checks require normal Python, not -O')
import ast, json, random, subprocess, time, types
from pathlib import Path
class Lib:
 def __init__(self): self.calls=0
 def get_exec_pc(self,cpu): self.calls+=1; return 0x83f21af0

def load(source,cap):
 tree=ast.parse(source); execute=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='execute');access=next(x for x in execute.body if isinstance(x,ast.FunctionDef) and x.name=='access')
 mod=ast.Module(body=[access],type_ignores=[]);ast.fix_missing_locations(mod)
 ctx=dict(lib=Lib(),cpu=None,events=[None]*cap,regs={0x01840000:17},args=types.SimpleNamespace(model=True,explore=False,low=False),proof=None,outbox=[],inbox=[],faults=[],dma=lambda *x:None)
 exec(compile(mod,'<actual-access>','exec'),ctx);return ctx

def check(source,cap):
 c=load(source,cap); f=c['access']; results=[f(0x01840000,4),f(0x01840000,4,31),f(0x12345678,4),f(0x12345678,4,9)]
 # QDMA trigger throws: diagnostics must still retain the original fault details.
 def fail_dma(*args): raise ValueError('synthetic bad transfer')
 c['dma']=fail_dma; f(0x01c0481c,4,1)
 return results,c['regs'],c['events'][cap:],c['faults']
def speed(source):
 c=load(source,3000); f=c['access'];t=time.perf_counter_ns()
 for _ in range(100000):f(0x01840000,4)
 return (time.perf_counter_ns()-t)/1e6,c['lib'].calls
old=subprocess.check_output(['git','show','2de7d2c:tools/oasis_stock_core.py'],text=True,encoding='utf-8');new=Path('tools/oasis_stock_core.py').read_text(encoding='utf-8')
for cap in (0,2999,3000): assert check(old,cap)==check(new,cap)
# Independent mixed-access sequence, including queue registers and invalid widths.
for cap in (0,2999,3000):
 x,y=load(old,cap),load(new,cap); rng=random.Random(5401)
 addrs=(0x01840000,0x01840020,0x01848000,0x01c00100,0x01c0481c,0x48094108,0x4809410c,0x480940c0,0x12345678)
 for _ in range(3000):
  addr=rng.choice(addrs); width=rng.choice((1,2,4)); value=rng.choice((None,0,1,0x12345678))
  assert x['access'](addr,width,value)==y['access'](addr,width,value)
 assert x['events']==y['events'] and x['regs']==y['regs'] and x['faults']==y['faults'] and x['outbox']==y['outbox']
trials=[{'baseline_ms':(a:=speed(old))[0],'baseline_pc_calls':a[1],'patched_ms':(b:=speed(new))[0],'patched_pc_calls':b[1]} for _ in range(3)]
print(json.dumps({'scope':'synthetic Python callback microbenchmark; no emulator or device; results not video FPS','calls_per_run':100000,'differential_caps':[0,2999,3000],'trials':trials},indent=2))
