"""Verify contiguous row packing independently; no guest or physical device."""
if not __debug__:
    raise RuntimeError('Differential checks require normal Python, not -O')
import json,time
n=1600*480
for kind in (bytes,bytearray,memoryview):
 for length in (0,1,1599,1600,1601,n-1,n,n+17):
  raw=bytes((i*19)&255 for i in range(length)); data=kind(raw)
  original=b''.join(data[i*1600:i*1600+1600] for i in range(480))
  assert original==bytes(memoryview(data)[:n]),(kind,length)
data=bytearray((i*19)&255 for i in range(n))
def old():return b''.join(data[i*1600:i*1600+1600] for i in range(480))
def new():return bytes(memoryview(data)[:n])
def bench(fn):
 t=time.perf_counter_ns()
 for _ in range(50):fn()
 return (time.perf_counter_ns()-t)/1e6
runs=[{'before_ms':bench(old),'after_ms':bench(new)} for _ in range(3)]
print(json.dumps({'scope':'synthetic contiguous buffer; not guest/display FPS','bytes':n,'calls_per_run':50,'type_and_length_cases':24,'runs':runs},indent=2))
