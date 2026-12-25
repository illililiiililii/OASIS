"""Offline .061 response replay through the CE bench's mailbox MMIO model.

ARM LDR/STR are test instructions. The DSP queue/pixels and ARM command
builders remain stock. No synthetic completion, no hardware IRQ claims.
"""
from contextlib import redirect_stdout
from struct import pack
import sys
from unicorn.arm_const import UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3
from oasis_guest_core import DspMixin


class OfflineBank:
    def write_mmio(self,cpu,offset,size,value,target):
        if offset!=0x100 or size!=4 or value!=4:
            raise ValueError('unexpected mailbox write')


class MailReplay(DspMixin,OfflineBank):
    independent=True
    enabled=4

    def __init__(self,cpu,options):
        self.cpu=cpu
        self.options=options
        options.pictures=[]
        options.drop_fence=None
        self.queue_pa=options.pa
        self.tick=0
        bank=(0x48094000,)
        cpu.mmio_map(bank[0],4096,self.read_mmio,bank,self.write_mmio,bank)
        # LDR r2, [r1,#0x44] / STR r3,[r1,#0x100] on the replay CPU.
        cpu.mem_write(0x10010,pack('<2I',0xe5912044,0xe5813100))
        cpu.reg_write(UC_ARM_REG_R1,bank[0])
        cpu.reg_write(UC_ARM_REG_R3,4)

    def clock_ticks(self):
        return self.tick

    def read_reply(self,word,issued,elapsed):
        if self.pending or self.reply is not None:
            raise ValueError('undrained replay IRQ')
        self.tick+=1
        with redirect_stdout(sys.stderr):
            self._deliver(self.cpu,word,issued,elapsed)
        if not self.irq_pending():
            raise ValueError('missing replay IRQ')
        self.cpu.emu_start(0x10010,0x10014)
        if self.reply is not None or self.cpu.reg_read(UC_ARM_REG_R2)!=word or not self.irq_pending():
            raise ValueError('reply read lost pending status')

    def clear(self):
        self.tick+=1
        self.cpu.emu_start(0x10014,0x10018)
        if self.irq_pending() or self.received!=self.acknowledged:
            raise ValueError('missing W1C')
