"""Validate lower-register-only NEON row kernel in a synthetic Unicorn CPU."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import random
import struct
import time
from capstone import Cs,CS_ARCH_ARM,CS_MODE_ARM
from elftools.elf.elffile import ELFFile
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM,UC_HOOK_BLOCK
from unicorn.arm_const import (UC_CPU_ARM_CORTEX_A8,UC_ARM_REG_C1_C0_2,UC_ARM_REG_FPEXC,
    UC_ARM_REG_D0,UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,UC_ARM_REG_SP,UC_ARM_REG_LR,UC_ARM_REG_PC)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('elf',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    with a.elf.open('rb') as f:
        elf=ELFFile(f);sec=elf.get_section_by_name('.text');base,code=sec['sh_addr'],sec.data()
    cs=Cs(CS_ARCH_ARM,CS_MODE_ARM)
    asm=[f'{i.address:08x} {bytes(i.bytes).hex()} {i.mnemonic} {i.op_str}' for i in cs.disasm(code,base)]
    w,h=800,480;rng=random.Random(20261215+w)
    ys,uvs,pitch=w+8,w//2+4,w*2+16
    y=rng.randbytes(ys*h);u=rng.randbytes(uvs*h//2);v=rng.randbytes(uvs*h//2)
    reference=bytearray([0xa5])*(pitch*h)
    for row in range(h):
        for x in range(0,w,2):
            pos=row*pitch+2*x
            reference[pos:pos+4]=bytes((u[(row//2)*uvs+x//2],y[row*ys+x],v[(row//2)*uvs+x//2],y[row*ys+x+1]))
    results=[]
    for repeat in range(3):
        cpu=Uc(UC_ARCH_ARM,UC_MODE_ARM);cpu.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8)
        cpu.mem_map(0x10000,0x10000);cpu.mem_write(base,code);cpu.mem_map(0x200000,0x500000)
        cpu.reg_write(UC_ARM_REG_C1_C0_2,0xf00000);cpu.reg_write(UC_ARM_REG_FPEXC,0x40000000)
        for address,blob in ((0x200000,y),(0x300000,u),(0x380000,v)):cpu.mem_write(address,blob)
        cpu.mem_write(0x400000,bytes([0xa5])*(pitch*h+32))
        preserved=[0xbeef000000000000+i for i in range(16)]
        for i,value in enumerate(preserved):cpu.reg_write(UC_ARM_REG_D0+16+i,value)
        slots=[0]
        def hook(_,addr,size,data):slots[0]+=size//4
        cpu.hook_add(UC_HOOK_BLOCK,hook)
        wall,process=time.perf_counter_ns(),time.process_time_ns()
        for row in range(h):
            for reg,val in ((UC_ARM_REG_R0,0x200000+row*ys),(UC_ARM_REG_R1,0x300000+(row//2)*uvs),
                            (UC_ARM_REG_R2,0x380000+(row//2)*uvs),(UC_ARM_REG_R3,0x400000+row*pitch),
                            (UC_ARM_REG_SP,0x6ff000),(UC_ARM_REG_LR,0x1f000)):cpu.reg_write(reg,val)
            cpu.mem_write(0x6ff000,struct.pack('<I',w))
            cpu.emu_start(base,0x1f000,count=100000)
            assert cpu.reg_read(UC_ARM_REG_PC)==0x1f000
        wall,process=time.perf_counter_ns()-wall,time.process_time_ns()-process
        out=bytes(cpu.mem_read(0x400000,pitch*h+32))
        assert out[:pitch*h]==reference and out[pitch*h:]==bytes([0xa5])*32
        assert [cpu.reg_read(UC_ARM_REG_D0+16+i) for i in range(16)]==preserved
        results.append(dict(repeat=repeat+1,host_wall_ns=wall,host_cpu_ns=process,
                            translated_block_arm_slots=slots[0],output_sha256=sha256(out).hexdigest()))
    with a.output.open('x',encoding='utf-8') as f:
        json.dump(dict(scope='isolated explicitly enabled Unicorn CPU; not WinCE or hardware',asm=asm,results=results),f,indent=2);f.write('\n')


if __name__=='__main__':main()
