"""Offline transition tests only. No IOCTL, guest or physical device."""
from pathlib import Path
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC
from oasis_pages26_arm import compile_probe


def run():
    cpu, pc = compile_probe(Path(__file__).with_name('oasis_pool33.c').read_text(encoding='utf-8-sig'))
    pattern = bytes(range(256))*3000
    cpu.mem_map(0x32000000,188*4096)
    cpu.mem_map(0x33000000,188*4096)
    cpu.mem_write(0x32000000,pattern)
    cpu.reg_write(UC_ARM_REG_SP, 0x2fff0)
    cpu.reg_write(UC_ARM_REG_LR, 0x2fff8)
    cpu.emu_start(pc, 0x2fff8, count=10000000)
    if cpu.reg_read(UC_ARM_REG_PC) != 0x2fff8:
        raise RuntimeError('probe did not return')
    if cpu.reg_read(UC_ARM_REG_R0):
        raise AssertionError('failed C line %d' % cpu.reg_read(UC_ARM_REG_R0))
    if cpu.mem_read(0x33000018,768000)!=pattern:
        raise AssertionError('packed UYVY mismatch')
    print('ARM lease: pool cache, retirement, revocation and unmap passed')


if __name__ == '__main__':
    run()
