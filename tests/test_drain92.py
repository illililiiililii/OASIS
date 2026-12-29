"""Isolated ARM control-flow probes for remote shutdown. No CE image or phone."""
import os
from pathlib import Path
from struct import pack
import subprocess
from tempfile import TemporaryDirectory
import unittest

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC


class Drain(unittest.TestCase):
    bus=False
    @classmethod
    def setUpClass(cls):
        compiler=Path(os.environ['GD13MY_HOME_CC']).resolve(strict=True)
        repo=Path(__file__).resolve().parents[1]
        with TemporaryDirectory(dir=repo.parent/'Temp') as tmp:
            elf=Path(tmp)/'trial.elf'
            binary=elf.with_suffix('.bin')
            subprocess.run([compiler,'-march=armv4t','-marm','-Os','-Wall','-Wextra','-Werror',
                            '-ffreestanding','-nostdlib','-fno-stack-protector','-fno-jump-tables',
                            *(['-DOASIS_BUS_TAIL92=1'] if cls.bus else []),
                            '-I',repo/'src/ce','-Wl,-e,trial,-Ttext=0x10000',
                            repo/'tests/drain92_probe.c','-o',elf],cwd=tmp,check=True)
            subprocess.run([compiler.with_name('arm-none-eabi-objcopy.exe'),'-O','binary',
                            '-j','.text',elf,binary],cwd=tmp,check=True)
            cls.code=binary.read_bytes()
            if not 0<len(cls.code)<4096:
                raise ValueError('unexpected ARM extent')

    def check(self,expected,mode=0,completed=30,aborted=500,loss=500,tick=0):
        for cursor in range(4):
            with self.subTest(mode=mode,cursor=cursor):
                cpu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
                cpu.mem_map(0x10000,4096)
                cpu.mem_write(0x10000,self.code)
                cpu.mem_map(0x20000,0x8000)
                cpu.mem_write(0x20000,pack('<5I',tick,0,completed,aborted,loss))
                cpu.reg_write(UC_ARM_REG_R0,mode)
                cpu.reg_write(UC_ARM_REG_R1,cursor)
                cpu.reg_write(UC_ARM_REG_SP,0x28000)
                cpu.reg_write(UC_ARM_REG_LR,0x10ffc)
                cpu.emu_start(0x10000,0x10ffc,count=20000)
                self.assertEqual(cpu.reg_read(UC_ARM_REG_PC),0x10ffc)
                self.assertEqual(cpu.reg_read(UC_ARM_REG_R0),expected)

    def test_ownership_and_stream_guards(self):
        for mode in range(1,15):
            self.check(0,mode)

    def test_done_header_and_bounded_timeout(self):
        self.check(96,15)
        self.check(126)
        self.check(177,completed=500)
        self.check(126,tick=0xfffffff0)

    def test_abort_on_loss_or_exit(self):
        self.check(0,aborted=0)
        self.check(12,aborted=10)
        self.check(6,loss=5)
        self.check(51,loss=50)
        self.check(63,aborted=63)


class BusDrain(Drain):
    bus=True

    def test_done_header_and_bounded_timeout(self):
        self.check(189,15)
        self.check(219)
        self.check(270,completed=500)
        self.check(219,tick=0xfffffff0)
        self.check(270,completed=90)
        self.check(102,loss=100)
        self.check(186,aborted=185)
        self.check(207,tick=0xffffff88,loss=205)
