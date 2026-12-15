"""Observe .061 moviDisk waits only in a disposable FF10 reverse trial."""
from collections import Counter
import sys
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_SP
from gd13my_arm import instruction
from av14_mmc import probe, trial

# moviDisk.dll 36b3f76a...ed38. RVA, instruction and next word.
SITES = {
    0x121b0: (0xe3a07000, 0xe28d3004),
    0x14da0: (0xebfffdc4, 0xe5952130),
    0x150c0: (0xe28d2000, 0xe1a01008),
    0x15134: (0xebfffcdf, 0xeaffffe0),
    0x15138: (0xeaffffe0, 0xeb0002d7),
    0x154b4: (0xebfffeea, 0xe1a04000),
    0x15550: (0xeb0002da, 0xe3580000),
    0x16878: (0xeb000210, 0xe3500000),
    0x1687c: (0xe3500000, 0x1a000006),
}


def match(cpu, pc, words):
    return all(instruction(cpu, pc+4*i)==word for i,word in enumerate(words))


def driver_base(cpu,pc):
    # MMIO callbacks can report the start of the ARG/CMD block.
    base=(pc & ~4095)-0x13000
    if base<0 or pc-base not in (0x13bd0,0x13bd4) or not match(
            cpu,base+0x13bd0,(0xe5876108,0xe587510c,0xe59a000c,0xeb000937)):
        return None
    return base


class Driver(probe('short')):
    counts14 = None

    def record(self, kind, **data):
        super().record(kind, **data)
        if kind=='rb-read':
            cpu=self.cpu
            pc=cpu.reg_read(UC_ARM_REG_PC)
            base=driver_base(cpu,pc)
            if base is None:
                self.log13('driver_unmatched',offset=pc&4095)
                return
            self.counts14=Counter()
            stacks={}
            def observe(cpu,address,size,_):
                rva=address-base
                if size!=4 or not match(cpu,address,SITES[rva]):
                    return
                sp=cpu.reg_read(UC_ARM_REG_SP)
                same_stack=stacks.setdefault(rva,sp)==sp
                key=hex(rva)
                info={}
                if rva==0x16878:
                    info['timeout']=cpu.reg_read(UC_ARM_REG_R1)
                if rva in (0x15138,0x1687c):
                    info['result']=cpu.reg_read(UC_ARM_REG_R0)
                group=(key,same_stack,info.get('timeout'),info.get('result'))
                self.counts14[group]+=1
                n=self.counts14[group]
                if n<=4 or not n&(n-1):
                    self.log13('driver_site',rva=key,same_stack=same_stack,n=n,**info,
                               registers=[self.card.read(i,4) for i in (0x130,0x134,0x138)],
                               dma_enabled=self.card.dma_enabled)
            for rva in SITES:
                cpu.hook_add(UC_HOOK_CODE,observe,begin=base+rva,end=base+rva)
            self.log13('driver_attached')

    def log13(self, kind, **data):
        if kind=='mmc_deadline' and self.counts14 is not None:
            data['observations']=[[*k,v] for k,v in self.counts14.items()]
        super().log13(kind,**data)


if __name__=='__main__':
    trial.VirtualTiming=Driver
    sys.exit(trial.main('control14',sys.argv[1]))
