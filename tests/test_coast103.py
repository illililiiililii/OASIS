"""Run the exact compact Home background unpacker in isolated ARM RAM."""
import struct
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase,skipUnless

from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_LR,UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_PC,UC_ARM_REG_SP
from test_ce_audio_preemption import CC,ROOT
from build_gd13my_home_trial import coast54,coast103


@skipUnless(CC.is_file(),'ARM compiler required')
class Background(TestCase):
    def test_exact_pixels_and_bounds(self):
        packed=coast103()
        old=coast54()
        expected=b''.join(struct.pack('<H',v)*n for n,v in struct.iter_unpack('<HH',old))
        self.assertEqual((len(old),len(packed),len(expected)),(34196,25644,90112))
        with TemporaryDirectory() as t:
            elf=Path(t)/'expand.elf'
            binary=elf.with_suffix('.bin')
            subprocess.run([CC,'-march=armv4t','-marm','-Os','-ffreestanding','-nostdlib',
                            '-I',ROOT/'src/ce/experiments','-x','c','-','-Wl,-e,entry,-Ttext=0x10000',
                            '-o',elf],check=True,input=b'#include <stdint.h>\n#include "coast103.h"\n'
                            b'unsigned entry(uint16_t *o,const uint16_t *c){return expand_coast103(o,c);}')
            subprocess.run([CC.with_name('arm-none-eabi-objcopy.exe'),'-O','binary',elf,binary],check=True)
            entry,=struct.unpack_from('<I',elf.read_bytes(),24)
            code=binary.read_bytes()
        for delta in (0,-1,1,None):
            data=bytearray(packed)
            if delta!=0:
                i=next(i for i in range(len(data)-1,17095,-1) if 1<data[i]<255)
                data[i]=0 if delta is None else data[i]+delta
            cpu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
            cpu.mem_map(0x10000,0x10000)
            cpu.mem_write(0x10000,code)
            cpu.mem_write(0x12000,bytes(data))
            cpu.mem_map(0x30000,len(expected))
            cpu.reg_write(UC_ARM_REG_R0,0x30000)
            cpu.reg_write(UC_ARM_REG_R1,0x12000)
            cpu.reg_write(UC_ARM_REG_SP,0x1f000)
            cpu.reg_write(UC_ARM_REG_LR,0x1ff00)
            cpu.emu_start(entry,0x1ff00,count=1000000)
            self.assertEqual(cpu.reg_read(UC_ARM_REG_PC),0x1ff00)
            self.assertEqual(cpu.reg_read(UC_ARM_REG_R0),0 if delta!=0 else 45056)
            self.assertEqual(cpu.mem_read(0x12000,len(data)),data)
            if delta==0:
                self.assertEqual(cpu.mem_read(0x30000,len(expected)),expected)
