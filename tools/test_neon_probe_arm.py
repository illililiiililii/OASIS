"""Execute only the diagnostic assembly in a synthetic enabled Unicorn CPU."""
import argparse
import json
from pathlib import Path
import struct
from elftools.elf.elffile import ELFFile
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import (UC_CPU_ARM_CORTEX_A8, UC_ARM_REG_C1_C0_2,
    UC_ARM_REG_FPEXC, UC_ARM_REG_D0, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2,
    UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('elf',type=Path)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    with args.elf.open('rb') as f:
        elf=ELFFile(f)
        section=elf.get_section_by_name('.text')
        addr,code=section['sh_addr'],section.data()
    assert addr==0x10000 and len(code)<0x1000
    cpu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    cpu.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8)
    cpu.mem_map(0x10000,0x1000)
    cpu.mem_write(addr,code)
    cpu.mem_map(0x20000,0x10000)
    cpu.reg_write(UC_ARM_REG_C1_C0_2,0xf00000)
    cpu.reg_write(UC_ARM_REG_FPEXC,0x40000000)
    values=[0x1234567800000000+i for i in range(32)]
    preserved=[0xabcdef0000000000+i for i in range(8)]
    cpu.mem_write(0x20000,struct.pack('<32Q',*values))
    for i,value in enumerate(preserved): cpu.reg_write(UC_ARM_REG_D0+8+i,value)
    for reg,value in ((UC_ARM_REG_R0,0x20000),(UC_ARM_REG_R1,0x21000),(UC_ARM_REG_R2,1000),
                      (UC_ARM_REG_SP,0x2f000),(UC_ARM_REG_LR,0x10f00)):
        cpu.reg_write(reg,value)
    cpu.emu_start(addr,0x10f00,count=10000)
    assert cpu.reg_read(UC_ARM_REG_PC)==0x10f00
    assert list(struct.unpack('<32Q',cpu.mem_read(0x21000,256)))==values
    assert [cpu.reg_read(UC_ARM_REG_D0+8+i) for i in range(8)]==preserved
    with args.output.open('x',encoding='utf-8') as f:
        json.dump({'scope':'synthetic enabled Unicorn, one thread, no OS scheduling',
                   'd0_d31_pattern_match':True,'callee_saved_d8_d15_restored':True},f,indent=2);f.write('\n')


if __name__=='__main__': main()
