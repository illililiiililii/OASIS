"""Sample guest PCs during one GDI call; scheduling may include unrelated threads."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
from time import perf_counter, process_time
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC
import av13_virtual

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('name')
a=p.parse_args()
if not a.name.isascii() or not a.name.isalnum():
    raise ValueError('Expected a fresh alphanumeric name')
output=av13_virtual.WORK/'accel10/av13'/a.name/'terra14-gdi-sample.json'
original_main=av13_virtual.v.main

class SampleGDI(av13_virtual.VirtualTiming):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.profile14=None
        self.finished14=False
        self.cpu.hook_add(UC_HOOK_CODE,self.gdi_entry14,begin=0x4001f2cc,end=0x4001f2cc)

    def gdi_entry14(self,cpu,address,size,user):
        if self.finished14 or self.profile14 is not None or b'i30 CE projection frame presented.' not in self.uart.output:
            return
        ret=cpu.reg_read(UC_ARM_REG_LR)&~1
        self.profile14=dict(entry=hex(address),return_address=hex(ret),start_host=perf_counter(),
                            start_cpu=process_time(),start_ticks=self.clock_ticks(),pages=Counter(),samples=0)
        self.next_sample14=self.clock_ticks()
        self.return_hook14=cpu.hook_add(UC_HOOK_CODE,self.gdi_return14,begin=ret,end=ret)

    def gdi_return14(self,cpu,address,size,user):
        if self.profile14 is None:
            return
        p=self.profile14
        p.update(end_host=perf_counter(),end_cpu=process_time(),end_ticks=self.clock_ticks(),
                 pages=dict(p['pages']),caveat='poll-time PCs may include preempting threads; not a call graph')
        with output.open('x',encoding='ascii') as f:
            json.dump(p,f,indent=2);f.write('\n')
        cpu.hook_del(self.return_hook14)
        self.profile14=None
        self.finished14=True

    def poll_devices(self,cpu):
        if self.profile14 is not None and self.clock_ticks()>=self.next_sample14:
            pc=cpu.reg_read(UC_ARM_REG_PC)
            self.profile14['pages'][hex(pc & ~0xfff)]+=1
            self.profile14['samples']+=1
            self.next_sample14=self.clock_ticks()+262  # approximately 8 guest ms
        return super().poll_devices(cpu)

def software_main():
    i=sys.argv.index('--acceleration')
    if sys.argv[i+1]!='directdraw':
        raise ValueError('Unexpected acceleration')
    sys.argv[i+1]='software'
    return original_main()

av13_virtual.v.main=software_main
av13_virtual.VirtualTiming=SampleGDI
raise SystemExit(av13_virtual.main('h264bsd',a.name))
