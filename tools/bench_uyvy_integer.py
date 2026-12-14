"""Compare isolated ARM integer I420/UYVY kernels against Python pixel reference."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import random
import struct
import time
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
from elftools.elf.elffile import ELFFile
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_BLOCK
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_SP,UC_ARM_REG_LR,UC_ARM_REG_PC,UC_CPU_ARM_CORTEX_A8)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('elf',type=Path)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    raw=a.elf.read_bytes()
    with a.elf.open('rb') as f:
        elf=ELFFile(f)
        text=elf.get_section_by_name('.text')
        base,code=text['sh_addr'],text.data()
        syms={s.name:s['st_value'] for s in elf.get_section_by_name('.symtab').iter_symbols()}
    cs=Cs(CS_ARCH_ARM,CS_MODE_ARM)
    ops=Counter(i.mnemonic for i in cs.disasm(code,base))
    if any(name.startswith('v') for name in ops): raise ValueError('unexpected vector instruction')
    results=[]
    for w,h in ((4,2),(318,240),(800,480)):
        ys=w+8;cs_stride=w//2+4;pitch=w*2+16
        rng=random.Random(20261215+w)
        y=rng.randbytes(ys*h);u=rng.randbytes(cs_stride*(h//2));v=rng.randbytes(cs_stride*(h//2))
        expected=bytearray([0xa5])*(pitch*h)
        for r in range(h):
            for x in range(0,w,2):
                pos=r*pitch+2*x
                expected[pos:pos+4]=bytes((u[(r//2)*cs_stride+x//2],y[r*ys+x],
                                            v[(r//2)*cs_stride+x//2],y[r*ys+x+1]))
        for name in ('uyvy_reference','uyvy_paired'):
            for repeat in range(3):
                cpu=Uc(UC_ARCH_ARM,UC_MODE_ARM);cpu.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8)
                cpu.mem_map(0x10000,0x10000);cpu.mem_write(base,code)
                cpu.mem_map(0x200000,0x500000)
                for address,blob in ((0x200000,y),(0x300000,u),(0x380000,v)):
                    cpu.mem_write(address,blob)
                cpu.mem_write(0x400000,bytes([0xa5])*(pitch*h+32))
                cpu.mem_write(0x600000,struct.pack('<9I',0x200000,0x300000,0x380000,0x400000,w,h,ys,cs_stride,pitch))
                cpu.reg_write(UC_ARM_REG_R0,0x600000);cpu.reg_write(UC_ARM_REG_SP,0x6ff000);cpu.reg_write(UC_ARM_REG_LR,0x1f000)
                slots=[0]
                def block(_,address,size,data): slots[0]+=size//4
                cpu.hook_add(UC_HOOK_BLOCK,block)
                wall,cput=time.perf_counter_ns(),time.process_time_ns()
                cpu.emu_start(syms[name],0x1f000,count=100000000)
                wall,cput=time.perf_counter_ns()-wall,time.process_time_ns()-cput
                assert cpu.reg_read(UC_ARM_REG_PC)==0x1f000
                output=bytes(cpu.mem_read(0x400000,pitch*h+32))
                assert output[:pitch*h]==expected and output[pitch*h:]==bytes([0xa5])*32
                results.append(dict(width=w,height=h,mode=name,repeat=repeat+1,host_wall_ns=wall,
                                    host_cpu_ns=cput,translated_block_arm_slots=slots[0],
                                    output_sha256=sha256(output).hexdigest(),output_bytes=w*h*2))
    with a.output.open('x',encoding='utf-8') as f:
        json.dump(dict(elf_sha256=sha256(raw).hexdigest(),mnemonics=ops,results=results,
                       scope='Unicorn ARMv7 integer; block slot approximation; no display, CE or real CPU'),f,indent=2);f.write('\n')


if __name__=='__main__':main()
