"""Capture the first missing IRQ edge without modifying the controller or guest."""
import json
import re
import sys
from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_PC, UC_ARM_REG_LR
import check89_live as live


class Stall(live.Origin89):
    def capture(self,op):
        super().capture(op)
        if op=='rear':
            cam=self.rear_camera
            controller=self.irq_controller
            assert controller.sources[24] is cam
            original=cam.bus_observer
            self.stall89=[]
            def bus(edge):
                original(edge)
                if len(self.stall89)>=8192:raise ValueError('capture exceeded')
                c=self.cpu
                self.stall89.append([self.clock_ticks(),edge,cam.frames,cam.completed_irqs,
                    int(controller.routes_irq(24)),controller.active,self.irq_counts.get(24,0),
                    int(cam.irq_pending()),c.reg_read(UC_ARM_REG_CPSR)&255,
                    hex(c.reg_read(UC_ARM_REG_PC)),hex(c.reg_read(UC_ARM_REG_LR)),
                    self.guest_exceptions.event_count])
            cam.bus_observer=bus
        elif op=='end':
            # Only executable identities and numeric exception metadata. No serial text or RAM dump.
            names=(b'gwes.exe',b'gddnavi.exe',b'ucomh_new.exe',b'btHabigp.exe',
                   b'device.exe',b'filesys.exe',b'nk.exe',b'dmb.exe',b'av.exe')
            raw=bytes(self.uart.output).lower()
            faults=[]
            for hit in re.finditer(rb'exception',raw):
                region=raw[max(0,hit.start()-32):hit.end()+300]
                faults.append(dict(names=[name.decode() for name in names if name.lower() in region],
                    tags=[(a.decode(),b.decode()) for a,b in re.findall(
                        rb'\b(exception|pc|lr|code|offset|epc|addr|fsr|far|pid|tid)[ =:#]+(?:0x)?([a-f0-9]{1,8})\b',region)]))
            with (self.output.parent/'stall89.json').open('x') as f:
                json.dump(dict(events=self.stall89,faults=faults),f)
            print('irq capture',len(self.stall89),len(faults),flush=True)


if __name__=='__main__':
    tag=sys.argv[1]
    if not __debug__ or not tag.startswith('compare89stall') or not tag.isalnum():
        raise ValueError('new forensic tag required')
    live.Origin89=Stall
    live.run('visit','early89','20','trace',tag)
