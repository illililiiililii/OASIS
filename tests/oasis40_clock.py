"""ARM calendar and elapsed checks from the separate, read-only CE probe."""
from pathlib import Path
from unicorn.arm_const import UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0
from oasis_pages26_arm import compile_probe

HEAD = """
typedef unsigned DWORD;
struct SYSTEMTIME {
    unsigned short wYear,wMonth,wDayOfWeek,wDay,wHour,wMinute,wSecond,wMilliseconds;
};
"""
BODY = """
extern "C" int probe(unsigned test) {
    SYSTEMTIME a = {2028,2,1,28,23,59,59,900}, b = {2028,2,2,29,0,0,2,900};
    DWORD tick = 0xfffffff0U, elapsed = 3000;
    switch (test) {
    case 1: a.wYear=b.wYear=2027; break;
    case 2: b=a; break;
    case 3: b.wYear=1601; break;
    case 4: b.wHour=24; break;
    case 5: b.wMonth=13; break;
    case 6: a.wMilliseconds=1000; break;
    case 7: b.wSecond=60; break;
    case 8: elapsed=5001; break;
    case 9: elapsed=1999; break;
    case 10: b.wMinute=60; break;
    case 11: b.wDay=0; break;
    case 12: b.wYear=2045; break;
    case 13: return preflight_elapsed(b,a,tick,tick+elapsed);
    case 14: b.wHour=1; break;
    case 15: a.wMonth=b.wMonth=4; b.wDay=31; break;
    case 16: a.wMonth=12; a.wDay=31; b.wYear=2029; b.wMonth=1; b.wDay=1; break;
    case 17: elapsed=5000; break;
    case 18: a.wMonth=2; a.wDay=29; b.wMonth=3; b.wDay=1; break;
    }
    return preflight_elapsed(a,b,tick,tick+elapsed);
}
"""

if __name__ == '__main__':
    code = Path(__file__).resolve().parents[1] / 'src/ce/experiments/ce_preflight_clock.h'
    cpu, pc = compile_probe(HEAD + code.read_text() + BODY,
                            flags=('-fshort-wchar','-fno-exceptions','-fno-rtti'), language='c++')
    for case in range(19):
        cpu.reg_write(UC_ARM_REG_SP, 0x2fff0)
        cpu.reg_write(UC_ARM_REG_LR, 0x2fff8)
        cpu.reg_write(UC_ARM_REG_R0, case)
        cpu.emu_start(pc, 0x2fff8, count=80000)
        if cpu.reg_read(UC_ARM_REG_PC)!=0x2fff8 or cpu.reg_read(UC_ARM_REG_R0)!=int(case in (0,16,17,18)):
            raise RuntimeError(case)
    print('CE clock ARM: 4 valid, 15 invalid or inconclusive, tick wrap included')
