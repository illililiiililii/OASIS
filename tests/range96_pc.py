"""CP15 view for one synchronous PC video mapping on a stopped guest."""
from threading import get_ident
from unicorn.arm_const import UC_ARM_REG_CPSR


class RangeRegisters:
    """Every page table word is fetched through the original reader. No PA is retained."""
    def __init__(self,cpu):
        self.owner=get_ident()
        self.cpu=cpu
        self.saved={}
        # Acquire every applicable register before the first page read.
        # A large request can cross the TTBR0/TTBR1 split.
        from gd13my_arm import cp15
        control=cp15(self,2,2)
        cp15(self,1)
        cp15(self,2,0)
        if control & 7:
            cp15(self,2,1)
        cp15(self,3)

    def cpr_read(self,*args):
        if self.owner!=get_ident() or self.cpu is None:
            raise RuntimeError('inactive map')
        if args not in self.saved:
            self.saved[args]=self.cpu.cpr_read(*args)
        return self.saved[args]

    def mem_read(self,address,size):
        if self.owner!=get_ident() or self.cpu is None:
            raise RuntimeError('inactive map')
        return self.cpu.mem_read(address,size)

    def finish(self,cpsr):
        if self.owner!=get_ident() or self.cpu is None:
            raise RuntimeError('inactive map')
        cpu,self.cpu=self.cpu,None
        try:
            if cpu.reg_read(UC_ARM_REG_CPSR)!=cpsr or any(
                    cpu.cpr_read(*key)!=value for key,value in self.saved.items()):
                raise RuntimeError('CPU state changed during video mapping')
        finally:
            self.saved.clear()
