"""Does the stock BT data abort and kernel dump overlap the camera IST gap?
Both cases are diagnostic only. No changes to firmware, timing, foreground, or verdict.
"""
import sys
import json
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R4
from check89_ist import Ist,live,instruction,rom,reader,module_details,verify,sha256,struct
from gd13my_guest_phone_guard import install_phone_event_guard,EVENT_STORE,EVENT_CODE


class Dump(Ist):
    guard=False

    def bind(self,trace):
        super().bind(trace)
        row,=(x for x in rom['contents'] if x['name'].lower()=='k.coredll.dll')
        s=module_details(row,reader)['sections'][0]
        raw=reader(int(s['stored_va'],16)+0x1b4b8-0x1000,284)[0]
        assert sha256(raw).hexdigest()=='ae4ad6e60ca3ecf67c6973b980de0c872c44dc1dbc487c23a29aa748a8f53cdf'
        self.dump89=[]
        def seen(cpu,addr,size,word):
            if size!=4 or instruction(cpu,addr)!=word:return
            if addr==EVENT_STORE:
                if cpu.reg_read(UC_ARM_REG_R1) or cpu.reg_read(UC_ARM_REG_R2)!=28:return
                if tuple(instruction(cpu,addr-8+4*i) for i in range(4))!=EVENT_CODE:return
            if len(self.dump89)>=512:raise ValueError('unexpected fault rate')
            event=cpu.reg_read(UC_ARM_REG_R4) if addr==EVENT_STORE else None
            self.dump89.append([self.clock_ticks(),hex(addr),event,self.rear_camera.frames,
                                self.rear_camera.completed_irqs,self.irq_counts.get(24,0)])
        self.cpu.hook_add(UC_HOOK_CODE,seen,EVENT_CODE[2],begin=EVENT_STORE,end=EVENT_STORE)
        for addr in (0xc006b4b8,0xc006b574,0xc006b578,0xc006b584,0xc006b59c,0xc006b5b8):
            word=struct.unpack_from('<I',raw,addr-0xc006b4b8)[0]
            self.cpu.hook_add(UC_HOOK_CODE,seen,word,begin=addr,end=addr)
        if self.guard:
            self.rejected89=install_phone_event_guard(self)

    def capture(self,op):
        super().capture(op)
        if op=='end':
            evidence=dict(events=self.dump89,guarded=self.guard,rejected=getattr(self,'rejected89',{}),
                          navi_ready=self.navigation_ready,qualification=False)
            with (self.output.parent/'dump89.json').open('x') as f:json.dump(evidence,f)
            print('dump timing',self.guard,len(self.dump89),flush=True)


if __name__=='__main__':
    verify()
    if not __debug__ or len(sys.argv)!=3 or sys.argv[1] not in ('observe','nullguard'):
        raise ValueError('observer or PC-only null guard')
    Dump.guard=sys.argv[1]=='nullguard'
    tag=sys.argv[2]
    if not tag.isalnum() or not tag.startswith('compare89dump'+sys.argv[1]):
        raise ValueError('must identify nullguard in tag')
    live.Origin89=Dump
    live.run('visit','early89','20','trace',tag)
