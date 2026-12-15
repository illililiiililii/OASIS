"""OASIS read-only boot handshake and AA bench telemetry. No emulated DSP reply."""
import json
from pathlib import Path
import runpy
from struct import unpack
import sys
from time import perf_counter

TOKENS = (b'OASIS16 STOP projected', b'OASIS16 STOP other', b'OASIS16 START request',
          b'OASIS16 START empty', b'OASIS16 FOCUS projected', b'OASIS16 FOCUS other',
          b'R15: STOP after regrant', b'R15: START on authorized surface',
          b'FF10: DD accepted', b'FF10: closed', b'FF10: first 800x480',
          b'DSP Version FAILED', b'InitShuttle', b'FF10: GDI fallback',
          b'i30 CE projection yielded', b'i30 CE projection resumed',
          b'i30 CE USB read cancelled')


def instrument(base):
    class Monitor(base):
        pos16 = 0
        prev16 = None
        seen16 = 0

        def record16(self, name, **extra):
            data = dict(event=name, ticks=self.clock_ticks(), t=perf_counter(), **extra)
            with Path(self.output).with_suffix('.boot16.jsonl').open('a',encoding='ascii') as f:
                print(json.dumps(data),file=f)

        def poll_devices(self,cpu):
            if self.clock_units >= self.next_poll_units:
                if self.clock_ticks()<350*32768 and self.seen16<48:
                    if self.contains_ram(0x83c00800,8):
                        a,b=unpack('<II',cpu.mem_read(0x83c00800,8))
                        status=(a==0xabcd5678,b==0x5a5a7c7c,a==0,b==0)
                    else:
                        status=()
                    if status!=self.prev16:
                        self.prev16=status
                        self.seen16+=1
                        self.record16('physical',state=status)
                raw=self.uart.output
                if len(raw)>self.pos16:
                    found=[]
                    for tag in TOKENS:
                        i=max(0,self.pos16-len(tag)+1)
                        while (i:=raw.find(tag,i))>=0:
                            found.append((i,tag.decode()))
                            i+=len(tag)
                    self.pos16=len(raw)
                    for idx,name in sorted(found):
                        self.record16(name,position=idx)
            return super().poll_devices(cpu)
    return Monitor


if __name__=='__main__':
    import view_gd13my as v
    v.WindowedRun=instrument(v.WindowedRun)
    sys.argv.pop(0)
    runpy.run_path(sys.argv[0],run_name='__main__')
