"""Replay a stock CE owner-switch fragment in a synthetic Cortex-A8 Unicorn VM.

CP10/11 and FPEXC are enabled only in this artificial CPU. This is not a
WinCE scheduler, firmware patch, feature override, or real-device safety test.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import (UC_CPU_ARM_CORTEX_A8, UC_ARM_REG_C1_C0_2,
    UC_ARM_REG_D0, UC_ARM_REG_FPEXC, UC_ARM_REG_FPSCR, UC_ARM_REG_R4, UC_ARM_REG_PC)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--astra-tools', required=True, type=Path)
    p.add_argument('--firmware', required=True, type=Path)
    p.add_argument('--output', required=True, type=Path)
    args = p.parse_args()
    sys.path.insert(0, str(args.astra_tools))
    from verify_av8 import inspect_rom, module_details, read_members
    parts = read_members((args.firmware/'BSP.hdr').read_bytes(), (args.firmware/'BSP.spd.000').read_bytes())
    image, = (raw for _, _, raw, entry, _ in parts if entry['name'] == 'kernel')
    assert sha256(image).hexdigest() == '272b17f49f8c3dd9854755b25a7e6f0173bffb9b53798126c1ecb3f025f7c91e'
    rom, read = inspect_rom(image, include_reader=True)
    mod = module_details(next(x for x in rom['contents'] if x['name'].lower()=='kernel.dll'), read)
    section = mod['sections'][0]
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    cpu.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8)
    cpu.mem_map(0x84000000, 0x60000)
    cpu.mem_map(0x85500000, 0x20000)
    cpu.mem_map(0x20000000, 0x10000)
    cpu.mem_write(int(section['runtime_va'],16), read(int(section['stored_va'],16), section['size'])[0])
    cpu.reg_write(UC_ARM_REG_C1_C0_2, 0xf00000)
    cpu.reg_write(UC_ARM_REG_FPEXC, 0x40000000)
    def put(address, value): cpu.mem_write(address, struct.pack('<I', value))
    def word(address): return struct.unpack('<I', cpu.mem_read(address,4))[0]
    a, b, state, ptr = 0x20004000, 0x20006000, 0x20002000, 0x85517704
    put(ptr, state)
    put(state+0xb4, a)
    put(state+0x94, b)
    a_low = [0x1111000000000000+i for i in range(16)]
    a_high = [0xaaaa000000000000+i for i in range(16)]
    b_low = [0x2222000000000000+i for i in range(16)]
    b_high = [0xbbbb000000000000+i for i in range(16)]
    for i, value in enumerate(a_low+a_high): cpu.reg_write(UC_ARM_REG_D0+i, value)
    for i, value in enumerate(b_low): cpu.mem_write(b+0xac+8*i, struct.pack('<Q', value))
    put(b+0xa4, 0x00800000)
    cpu.reg_write(UC_ARM_REG_FPSCR, 0x00400000)
    def switch(owner):
        put(state+0x94,owner)
        cpu.reg_write(UC_ARM_REG_R4,ptr)
        cpu.emu_start(0x8401fb18,0x8401fb54,count=1000)
        assert cpu.reg_read(UC_ARM_REG_PC)==0x8401fb54
    switch(b)
    first = [cpu.reg_read(UC_ARM_REG_D0+i) for i in range(32)]
    assert first[:16] == b_low and first[16:] == a_high
    assert word(a+0xa4)==0x00400000 and cpu.reg_read(UC_ARM_REG_FPSCR)==0x00800000
    for i, value in enumerate(b_high): cpu.reg_write(UC_ARM_REG_D0+16+i,value)
    switch(a)
    second = [cpu.reg_read(UC_ARM_REG_D0+i) for i in range(32)]
    assert second[:16] == a_low and second[16:] == b_high
    assert word(b+0xa4)==0x00800000 and cpu.reg_read(UC_ARM_REG_FPSCR)==0x00400000
    mismatches = 0
    for iteration in range(128):
        # Model two owners altering upper registers between original switch slices.
        switch(b)
        for i, value in enumerate(b_high): cpu.reg_write(UC_ARM_REG_D0+16+i, value ^ iteration)
        switch(a)
        mismatches += sum(cpu.reg_read(UC_ARM_REG_D0+16+i) != a_high[i] for i in range(16))
        assert all(cpu.reg_read(UC_ARM_REG_D0+i) == a_low[i] for i in range(16))
    assert mismatches == 128*16
    result = {'scope':'counterfactual synthetic Unicorn context fragments, not actual WinCE scheduling',
              'switches':258,'upper_d_mismatches':mismatches,'d0_d15_restored':True,'d16_d31_contamination_reproduced':True,
              'fpscr_saved_restored':True,'a_fpscr':hex(word(a+0xa4)),'b_fpscr':hex(word(b+0xa4)),
              'a_d16_expected':hex(a_high[0]),'a_d16_observed':hex(second[16]),
              'cpacr_fpexc':'enabled in isolated emulator only'}
    with args.output.open('x',encoding='utf-8') as out:
        json.dump(result,out,indent=2); out.write('\n')


if __name__ == '__main__': main()
