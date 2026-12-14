"""Disposable .061 viewer only. Queue the same guest-tick virtual panel sequence."""
import json
from time import time
from pathlib import Path
from gd13my_arm import instruction
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_LR
from observe_ce_dispatch import owner_token

EVENTS = ((19905000, 'dmb',True),(19912000,'dmb',False),
          (20430000,'reverse',True),(25700000,'reverse',False))


def fixture(base):
    class Sequence(base):
        step = 0

        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs)
            self.lock_starts = {}
            for addr in (0xc02d3fcc,0xc02d3fdc):
                self.cpu.hook_add(UC_HOOK_CODE,self.observe_lock,begin=addr,end=addr)

        def observe_lock(self,cpu,pc,size,_):
            if self.step == 0 or self.step == len(EVENTS):
                return
            try:
                if instruction(cpu,pc) != 0xe59fc004:
                    return
                ptr = cpu.reg_read(UC_ARM_REG_R0)
                owner = owner_token(cpu)
                if not owner:
                    return
                key = (owner,ptr)
                now = time()
                if pc == 0xc02d3fcc:
                    other = instruction(cpu,ptr+4)
                    self.lock_starts.setdefault(key,[]).append((now,other,cpu.reg_read(UC_ARM_REG_LR)))
                elif self.lock_starts.get(key):
                    start,other,caller = self.lock_starts[key].pop()
                    if now-start >= 0.025:
                        self.record('lock',start=start,owner=owner,prior=hex(other) if other else None,
                                    caller=hex(caller),elapsed=now-start)
            except (ValueError, IndexError):
                return

        def record(self,kind,**fields):
            with Path(self.output).with_suffix('.av8.jsonl').open('a') as out:
                print(json.dumps(dict(kind=kind,host=time(),ticks=self.clock_ticks(),
                                      uart=len(self.uart.output),**fields)),file=out)

        def poll_devices(self,cpu):
            super().poll_devices(cpu)
            if self.step < len(EVENTS) and self.controls is not None:
                tick,key,pressed = EVENTS[self.step]
                if self.clock_ticks() >= tick:
                    self.controls.put((key,pressed))
                    self.step += 1
                    self.record('queued',key=key,pressed=pressed)
    return Sequence
