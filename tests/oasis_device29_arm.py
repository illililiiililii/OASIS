"""ARM device policy dispatch and field parser, without a WinCE guest."""
from pathlib import Path
from struct import unpack
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP
from oasis_pages26_arm import compile_probe
from gd13my_field_accel_log import summarize, DSP_UNVERIFIED_V1


def run(detail):
    flags = ['-ffunction-sections','-fdata-sections','-Wl,--gc-sections']
    if detail:
        flags.append('-DI30_FIELD_DIAGNOSTICS')
    cpu, pc = compile_probe(Path(__file__).with_name('oasis_device29.c').read_text(encoding='utf-8-sig'),
                            flags=flags)
    cpu.reg_write(UC_ARM_REG_SP, 0x2fff0)
    cpu.reg_write(UC_ARM_REG_LR, 0x2fff8)
    cpu.emu_start(pc, 0x2fff8, count=10000)
    if cpu.reg_read(UC_ARM_REG_PC)!=0x2fff8 or cpu.reg_read(UC_ARM_REG_R0):
        raise AssertionError(cpu.reg_read(UC_ARM_REG_R0))
    if not detail:
        return
    rows = []
    for i in range(4):
        addr, a, b = unpack('<3I',cpu.mem_read(0x24000+i*12,12))
        event = bytes(cpu.mem_read(addr,32)).split(b'\0')[0]
        rows.append(b'1 %s %d %d\n' % (event,a,b))
    if rows != [b'1 dsp_fallback 10 0\n',b'1 dsp_unverified 1 127\n']*2:
        raise AssertionError(rows)
    key = 'dsp_unverified_policy_counts'
    if summarize(b''.join(rows))[key] != dict.fromkeys(DSP_UNVERIFIED_V1,2):
        raise AssertionError(rows)
    if key in summarize(rows[0]+rows[1][:-1]):
        raise AssertionError('torn record')
    for args in (b'1 0',b'2 127',b'1 128'):
        if summarize(b'1 dsp_unverified '+args+b'\n')[key] != {'unknown policy record':1}:
            raise AssertionError(args)


if __name__ == '__main__':
    run(False)
    run(True)
    cpu, pc = compile_probe(Path(__file__).with_name('oasis_device_metrics.c').read_text(),
                            flags=['-O2', '-fshort-wchar', '-ffunction-sections', '-fdata-sections', '-Wl,--gc-sections'])
    cpu.reg_write(UC_ARM_REG_SP, 0x2fff0)
    cpu.reg_write(UC_ARM_REG_LR, 0x2fff8)
    cpu.emu_start(pc, 0x2fff8, count=20000)
    if cpu.reg_read(UC_ARM_REG_PC) != 0x2fff8 or cpu.reg_read(UC_ARM_REG_R0):
        raise AssertionError(('device metrics', cpu.reg_read(UC_ARM_REG_R0)))
    print('ARM device dispatch: software only, error propagated, late/changed sink, v1 parser passed')
    print('ARM device metrics: opt-in debug sink, bounded sampling and no file I/O imports passed')
