"""Isolated ARM ELF harness for synchronous one-AU decoding. PC only."""
from elftools.elf.elffile import ELFFile
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC


class Fixed:
    buf = 0x2000000
    ret = 0x2100000

    def __init__(self, path):
        self.cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        with path.open('rb') as f:
            elf = ELFFile(f)
            self.sym = {s.name:s['st_value'] for s in elf.get_section_by_name('.symtab').iter_symbols()}
            segments = [s for s in elf.iter_segments() if s['p_type']=='PT_LOAD']
            top = max(s['p_vaddr']+s['p_memsz'] for s in segments)
            assert 0x10000 < top < 0x1000000
            self.cpu.mem_map(0x1000, ((top+4095)&~4095)-0x1000)
            for s in segments:
                self.cpu.mem_write(s['p_vaddr'],s.data())
            self.image = sum(s['p_filesz'] for s in segments)
            self.static = sum(s['p_memsz'] for s in segments)-self.image
        self.cpu.mem_map(0x1000000,0x400000)
        self.cpu.mem_map(self.buf,0x101000)
        self.peak = 0

    def call(self, name, *args):
        cpu=self.cpu
        cpu.reg_write(UC_ARM_REG_LR,self.ret)
        cpu.reg_write(UC_ARM_REG_SP,self.ret)
        for i,arg in enumerate(args):
            cpu.reg_write(UC_ARM_REG_R0+i,arg)
        cpu.emu_start(self.sym[name+'50'],self.ret,count=300000000 if name=='start' else 30000000)
        assert cpu.reg_read(UC_ARM_REG_PC)==self.ret
        n=cpu.reg_read(UC_ARM_REG_R0)
        return n if n < 2**31 else n-2**32

    def start(self, asc):
        assert len(asc)==2
        self.cpu.mem_write(self.buf,asc)
        return self.call('start',self.buf,len(asc))

    def decode(self, au, adts):
        if not 0 < len(au) <= 1545:
            raise ValueError('outside LC AU limit')
        self.cpu.mem_write(self.buf,au)
        n=self.call('step',self.buf,len(au),int(adts),self.buf+4096)
        if n!=4096:
            raise ValueError('decode error %d'%n)
        self.peak=max(self.peak,self.call('used'))
        return bytes(self.cpu.mem_read(self.buf+4096,n))

    def stop(self):
        return self.call('stop')
