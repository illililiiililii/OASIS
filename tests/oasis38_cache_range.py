"""OASIS range-cache launch, no decoder run or successful cache response.

Compile just the address planner for an isolated 32-bit little-endian CPU,
then transfer its arguments to the real .061 C64x+ code. Each invocation is
an independent fragment. No device, physical register access, or wait bypass.
"""
import hashlib
import os
import subprocess
import struct
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP
from oasis_pages26_arm import compile_probe
from oasis38_writer import (bind, DLL, C, P, U, Q, image, BRIDGE, SIZE, BASE, Bus,
                            Read, Write, EXIT, OP)

def issue(start, n):
    lib=bind(DLL)
    lib.c6x_set_reg.argtypes=(P,U,U)
    lib.c6x_set_reg.restype=None
    ram=image(BRIDGE)
    backing=(C.c_uint8*SIZE).from_buffer(ram)
    issue_log=[]
    samples=[]
    regs={}
    def rd(_,a,size):
        samples.append((lib.get_exec_pc(core),a,size))
        return regs.get(a,0)
    def wr(_,a,v,size):
        issue_log.append((lib.get_exec_pc(core),a,v,size))
        regs[a]=v
    bus=Bus(None,Read(rd),Write(wr))
    core=lib.new(C.byref(bus))
    if not core: raise MemoryError
    try:
        lib.set_isa(core,2)
        lib.map_ram(core,BASE,SIZE,backing)
        lib.reset(core,0x83d9b820)
        for i,v in ((4,start),(36,n),(6,1),(35,EXIT),(47,0x83d76928)):
            lib.c6x_set_reg(core,i,v)
        ticks=Q()
        for _ in range(512):
            pc=lib.get_pc(core)
            if pc==EXIT or lib.step(core,1,C.byref(ticks)): raise ValueError(hex(pc))
        assert issue_log==[(0x83d9b874,0x1844010,start,4),(0x83d9b894,0x1844014,n//4,4)]
        assert len(samples)>40 and all(r[1:]==(0x1844014,4) for r in samples)
        assert [r[0] for r in samples]==[0x83d9bc68,0x83d9bc80]+[0x83d9bc98]*(len(samples)-2)
        assert struct.unpack_from('<2I',ram,OP-BASE)==(14,1)
        words=issue_log[1][2]
        print(hex(start),n,'bytes, WC operand',hex(words),'low16',words&65535,'busy samples',len(samples))
        return words
    finally:
        lib.free(core)

def main():
    if not __debug__ or hashlib.sha256(DLL.read_bytes()).hexdigest()!=(
            '8ebd51c93f7fb70f794f7d65c1791ba523a9e03b636ac6730a299bbd58de3a5c'):
        raise ValueError('require pinned interpreter and assertions')
    # Check freestanding syntax only. Do not link or supply a BSP.
    subprocess.run([os.environ['GD13MY_HOME_CC'],'-std=c99','-Wall','-Werror',
                    '-fsyntax-only','-ffreestanding','-DOASIS_PUBLISH_COMPILE_ONLY',
                    '-x','c','src/dsp/oasis_uyvy_publish.h'],check=True)
    cpu,pc=compile_probe("""
#include "../../dsp/oasis_uyvy_publish.h"
int probe(uint32_t va,unsigned size,unsigned i,uint32_t *v) {
    return oasis_uyvy_band(va,size,i,v,v+1);
}
""")
    def plan(base,n,i):
        cpu.mem_write(0x20000,b'?'*8)
        for j,v in enumerate((base,n,i,0x20000)):
            cpu.reg_write(UC_ARM_REG_R0+j,v)
        cpu.reg_write(UC_ARM_REG_SP,0x2fff0)
        cpu.reg_write(UC_ARM_REG_LR,0x2fff8)
        cpu.emu_start(pc,0x2fff8,count=500)
        assert cpu.reg_read(UC_ARM_REG_PC)==0x2fff8
        if cpu.reg_read(UC_ARM_REG_R0):
            return struct.unpack('<II',cpu.mem_read(0x20000,8))
        assert cpu.mem_read(0x20000,8)==b'?'*8
    base=0x83700000  # model only. No surface accesses.
    for args in [(base+4,768000,0),(base,768128,0),(base,768000,3),
                 (0xffff0000,768000,0),(0,768000,0)]:
        assert plan(*args) is None
    # Negative control. Raw C64x+ store operand only. A WC model with
    # reserved bits would not necessarily behave like this echo register.
    assert issue(base,768000)>0xffff
    total=0
    for i in range(3):
        addr,n=plan(base,768000,i)
        assert addr==base+total and addr%128==n%128==0
        assert issue(addr,n)<=0xff80
        total+=n
    assert total==768000

if __name__=='__main__':
    main()
