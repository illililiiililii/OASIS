"""Exercise the actual preview loop and once-per-cycle policy on ARM."""

import os
import subprocess
import unittest
from array import array
from pathlib import Path
from struct import unpack_from
from tempfile import TemporaryDirectory

from oasis70_bank import APPROVED, ROOT, bank
from unicorn import UC_ARCH_ARM, UC_MODE_ARM, Uc
from unicorn.arm_const import (
    UC_ARM_REG_LR,
    UC_ARM_REG_PC,
    UC_ARM_REG_R0,
    UC_ARM_REG_R1,
    UC_ARM_REG_SP,
)


class Preview70(unittest.TestCase):
    def data(self):
        return bank()

    @unittest.skipUnless(
        ROOT.is_dir() and os.environ.get("GD13MY_HOME_CC"),
        "private PC audition assets and cross compiler",
    )
    def test_preview(self):
        cc = Path(os.environ["GD13MY_HOME_CC"])
        with TemporaryDirectory() as d:
            src = Path(d) / "test.c"
            src.write_text(
                """
#define OASIS_PAIR70
#include "chime66.h"
int play(unsigned prefs,unsigned end){
    Cycle66 c={0}; unsigned wait=0;
    if(!cue66(&c,1,0,7,1,&wait)||wait||cue66(&c,1,0,7,1,&wait))return 1;
    if(!cue66(&c,1,1,7,1,&wait)||wait!=4000||cue66(&c,1,1,7,1,&wait))return 2;
    if(cue66(&c,2,0,7,0,&wait)||cue66(&c,2,0,7,1,&wait)||wait)return 3;
    if(cue66(&c,3,0,0,1,&wait)||!cue66(&c,3,1,2,1,&wait)||wait)return 4;
    render66((int16_t*)0x40000,prefs,end);
    return 0;
}
""",
                encoding="ascii",
            )
            exe = src.with_suffix(".elf")
            binary = src.with_suffix(".bin")
            subprocess.run(
                [
                    cc,
                    "-I",
                    Path(__file__).resolve().parents[1] / "src/ce/experiments",
                    "-march=armv4t",
                    "-marm",
                    "-Os",
                    "-nostartfiles",
                    "-Wl,-e,play,-Ttext=0x10000,--defsym,pair70=0x200000",
                    src,
                    "-o",
                    exe,
                ],
                check=True,
            )
            subprocess.run(
                [
                    cc.with_name("arm-none-eabi-objcopy.exe"),
                    "-O",
                    "binary",
                    exe,
                    binary,
                ],
                check=True,
            )
            entry = unpack_from("<I", exe.read_bytes(), 24)[0]
            cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
            cpu.mem_map(0x10000, 0x400000)
            cpu.mem_write(0x10000, binary.read_bytes())
            data = self.data()
            cpu.mem_write(0x200000, data)
            for clip in range(4):
                samples = array("h", data[clip * 384000 : (clip + 1) * 384000])
                for gain in range(1, 5):
                    cpu.reg_write(UC_ARM_REG_R0, 8 * (clip // 2) + 16 * (gain - 1))
                    cpu.reg_write(UC_ARM_REG_R1, clip % 2)
                    cpu.reg_write(UC_ARM_REG_SP, 0x1F0000)
                    cpu.reg_write(UC_ARM_REG_LR, 0x1E0000)
                    cpu.emu_start(entry, 0x1E0000, count=8000000)
                    self.assertEqual(cpu.reg_read(UC_ARM_REG_PC), 0x1E0000)
                    self.assertEqual(cpu.reg_read(UC_ARM_REG_R0), 0)
                    actual = array("h", cpu.mem_read(0x40000, 768000))
                    self.assertTrue(
                        actual[::2]
                        == actual[1::2]
                        == array("h", (int(x * gain / 4) for x in samples))
                    )


class Approved71(Preview70):
    def data(self):
        if not APPROVED.is_dir():
            self.skipTest("private approved assets")
        return bank(APPROVED, approved=True)
