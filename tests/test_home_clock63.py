"""Check the .061 AV reader contract with firmware in isolated ARM RAM."""
from pathlib import Path
from struct import pack,unpack,unpack_from,iter_unpack
import unittest
import sys

import pefile
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_SP
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from home_clock63 import clock_assets, ARCHIVE_NAMES, app_files


BASE=Path(__file__).resolve().parents[1]/'build/native-faces-lcd/app/GD13MY'


@unittest.skipUnless(all((BASE/n).is_file() for n in ARCHIVE_NAMES),'local .061 assets required')
class Clock63(unittest.TestCase):
    def test_raster_budget(self):
        raw=clock_assets()['av_clock63']
        self.assertLess(len(raw),4096)
        self.assertEqual(sum(n for n,pixel in iter_unpack('<HH',raw)),192*59+42*27*2)
        self.assertNotIn(0xf818,[pixel for _,pixel in iter_unpack('<HH',raw)])

    def test_clock_copy(self):
        data=dict(app_files(*[(BASE/n).read_bytes() for n in ARCHIVE_NAMES]))['/Application/Av/LibClock.dll']
        image=pefile.PE(data=data)
        base=image.OPTIONAL_HEADER.ImageBase
        code=image.get_memory_mapped_image()
        self.assertEqual(base,0x100000)
        self.assertEqual(next(x.address for x in image.DIRECTORY_ENTRY_EXPORT.symbols
                              if x.name==b'lCGetClockSystemTime'),0x23f8)
        self.assertEqual(unpack_from('<I',code,0x2628)[0],0x104010)
        obj=unpack_from('<I',code,0x2404)[0]
        for hour,minute in ((0,0),(9,7),(12,0),(23,59)):
            cpu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
            cpu.mem_map(base,0x100000)
            cpu.mem_write(base,code)
            def hook(u,pc,size,_):
                r0=u.reg_read(UC_ARM_REG_R0)
                if pc==base+0x261c:
                    u.mem_write(r0,pack('<8H',2026,12,3,23,hour,minute,41,0))
                elif pc==base+0x27a0:
                    self.assertEqual(u.reg_read(UC_ARM_REG_R2),20)
                    u.mem_write(r0,bytes(u.mem_read(u.reg_read(UC_ARM_REG_R1),20)))
                else:
                    return
                u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
            cpu.hook_add(UC_HOOK_CODE,hook)
            out=base+0xfe000
            for addr,arg in ((0x2058,obj),(0x23f8,out)):
                cpu.reg_write(UC_ARM_REG_SP,base+0xff000)
                cpu.reg_write(UC_ARM_REG_LR,base+0xff800)
                cpu.reg_write(UC_ARM_REG_R0,arg)
                cpu.emu_start(base+addr,base+0xff800,count=300)
                self.assertEqual(cpu.reg_read(UC_ARM_REG_PC),base+0xff800)
                self.assertEqual(cpu.reg_read(UC_ARM_REG_R0),1)
            self.assertEqual(unpack('<5I',cpu.mem_read(out,20)),
                             (hour,hour if hour<=12 else hour-12,minute,41,0x10000 if hour<12 else 0x20000))
