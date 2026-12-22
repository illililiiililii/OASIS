"""Offline TI IVIDDEC2 contract experiment. No device, firmware or TI binaries."""
import argparse
from pathlib import Path
import subprocess
import tempfile

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import (UC_ARM_REG_LR, UC_ARM_REG_R0, UC_ARM_REG_R1,
                               UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_SP)

SOURCE = r"""
/* Explicit 32-bit ARM test types in place of XDC runtime headers. */
typedef void Void;
typedef void *Ptr;
typedef int Int, Int32, Bool;
typedef unsigned Uint32, Uns;
typedef short Int16;
typedef unsigned short Uint16;
typedef signed char Int8;
typedef unsigned char Uint8;
#include <ti/xdais/dm/ividdec2.h>

/* Separate observations, never a permission to recycle a physical buffer. */
unsigned probe(volatile IVIDDEC2_OutArgs *o, int displayed, int released, int in_use) {
    const int target = 7;
    unsigned flags = 0;
    o->size = sizeof(*o);
    o->outputID[0] = displayed;
    o->outputID[1] = 0;
    o->freeBufID[0] = released;
    o->freeBufID[1] = 0;
    o->outBufsInUseFlag = in_use;
    for (unsigned i=0; i<IVIDDEC2_MAX_IO_BUFFERS && o->outputID[i]; ++i)
        if (o->outputID[i]==target) flags |= 1;
    for (unsigned i=0; i<IVIDDEC2_MAX_IO_BUFFERS && o->freeBufID[i]; ++i)
        if (o->freeBufID[i]==target) flags |= 2;
    if (o->outBufsInUseFlag) flags |= 4;
    return flags;
}
"""


def run(packages, gcc):
    with tempfile.TemporaryDirectory() as tmp:
        obj = Path(tmp)/'probe.o'
        raw = Path(tmp)/'text.bin'
        subprocess.run([gcc, '-I', packages, '-x', 'c', '-', '-c', '-O2', '-marm',
                        '-mcpu=cortex-a8', '-mfloat-abi=soft', '-ffreestanding', '-o', obj],
                       input=SOURCE.encode(), check=True)
        subprocess.run([gcc.with_name(gcc.name.replace('gcc','objcopy')), '-O', 'binary',
                        '-j', '.text', obj, raw], check=True)
        code = raw.read_bytes()
    for display, release, reuse, expected in [(7,9,0,1),(9,7,0,2),(7,7,0,3),
                                              (7,0,1,5),(0,0,1,4),(0,0,0,0)]:
        cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        cpu.mem_map(0x10000, 0x30000)
        cpu.mem_write(0x10000,code)
        cpu.reg_write(UC_ARM_REG_SP,0x40000)
        cpu.reg_write(UC_ARM_REG_LR,0x11000)
        for reg, value in zip((UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3),
                              (0x20000,display,release,reuse)):
            cpu.reg_write(reg,value)
        cpu.emu_start(0x10000,0x11000,count=2000)
        if cpu.reg_read(UC_ARM_REG_R0) != expected:
            raise RuntimeError((display,release,reuse,expected))
    print('ARM IVIDDEC2: 6 cases passed, sizeof OutArgs =',
          int.from_bytes(cpu.mem_read(0x20000,4),'little'))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('packages',type=Path)
    parser.add_argument('gcc',type=Path)
    args = parser.parse_args()
    run(args.packages,args.gcc)
