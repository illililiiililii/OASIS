"""Exercise the compiled, relocated test-only codec and compare full I420 bytes."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from struct import pack, unpack
from time import time_ns
from types import SimpleNamespace
import unittest

import av
import pefile
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC

from build92_host import build
from gd13my_arm import RM, cp15
from host92_video import Planar, VideoDevice, INPUT, OUTPUT, disjoint, ranges, section
from sps15 import packets
from verify_ce_vid1_matrix import decoder, planar_bytes

BASE = 0x100000
STOP = 0x180000
ARENA = 0x400010
DATA = 0x600000
PLANES = 0x690000


class ArmCodec:
    color = False
    packed = False

    @classmethod
    def setUpClass(cls):
        cls.fixture = build(color=cls.color,packed=cls.packed)

    def setUp(self):
        self.cpu = cpu = Uc(UC_ARCH_ARM,UC_MODE_ARM)
        cpu.mem_map(0,0x800000)
        cpu.reg_write(UC_ARM_REG_SP,0x700000)
        self.guest = SimpleNamespace(cpu=cpu,contains_ram=lambda p,n: 0x100000 <= p < p+n <= 0x800000)
        for i in range(8):
            cpu.mem_write(0x4000+i*4,pack('<I',i*0x100000 | 0xc02))
        for crn,value in ((2,0x4000),(3,1),(1,cp15(cpu,1)|1)):
            cpu.cpr_write(15,0,crn,0,0,0,False,value)
        self.host = VideoDevice(self.guest,self.fixture,color=self.color,packed=self.packed)
        self.allocated = False
        with pefile.PE(data=self.fixture.data) as pe:
            self.symbols = {s.name.decode():BASE+s.address for s in pe.DIRECTORY_ENTRY_EXPORT.symbols}
            offsets = [i.address-pe.OPTIONAL_HEADER.ImageBase for i in pe.DIRECTORY_ENTRY_IMPORT[0].imports]
            cpu.mem_write(BASE,bytes(pe.get_memory_mapped_image(ImageBase=BASE)))
        self.assertEqual(len(offsets),3)
        for i,offset in enumerate(offsets):
            addr = STOP+4*(i+1)
            cpu.mem_write(addr,bytes.fromhex('1eff2fe1'))
            cpu.mem_write(BASE+offset,pack('<I',addr))
            cpu.hook_add(UC_HOOK_CODE,self.api,i,begin=addr,end=addr)

    def api(self,cpu,address,size,index):
        pointer = cpu.reg_read(UC_ARM_REG_R0)
        if index == 0:
            self.assertFalse(self.allocated)
            self.assertEqual((pointer,cpu.reg_read(UC_ARM_REG_R1)),(0,INPUT+OUTPUT))
            self.allocated = True
            cpu.reg_write(UC_ARM_REG_R0,ARENA)
        elif index == 1:
            self.assertTrue(self.allocated)
            self.assertEqual(pointer,ARENA)
            self.allocated = False
            cpu.reg_write(UC_ARM_REG_R0,0)
        else:
            self.host.bind(cpu,cpu.reg_read(UC_ARM_REG_LR))
            cpu.mem_write(pointer,pack('<Q',time_ns()//100+116444736000000000))

    def call(self,name,*args):
        for reg,arg in zip(RM,args):
            self.cpu.reg_write(reg,arg)
        self.cpu.reg_write(UC_ARM_REG_LR,STOP)
        self.cpu.emu_start(self.symbols[name],STOP,timeout=5000000)
        self.assertEqual(self.cpu.reg_read(UC_ARM_REG_PC),STOP)
        return self.cpu.reg_read(UC_ARM_REG_R0)


class Device(ArmCodec,unittest.TestCase):
    def test_complete_picture_and_reopen(self):
        for _ in range(2):
            ref = decoder()
            self.assertEqual(self.call('decoder_open'),0)
            self.assertNotEqual(self.call('decoder_open'),0)
            self.assertNotEqual(self.call('decoder_step',DATA,INPUT+1,PLANES),0)
            for packet in packets(31,30,3):
                frame, = ref.decode(av.Packet(packet))
                self.cpu.mem_write(DATA,packet)
                self.assertEqual(self.call('decoder_step',DATA,len(packet),PLANES),0)
                planes = unpack('<8I',self.cpu.mem_read(PLANES,32))
                start = ARENA+INPUT
                self.assertEqual(planes,(800,480,start,start+384000,start+480000,800,400,400))
                self.assertEqual(self.cpu.mem_read(start,OUTPUT),planar_bytes(frame))
            self.assertEqual(self.call('decoder_close'),0)
            self.assertFalse(self.allocated)
        result = self.host.finish()
        self.assertEqual((result['frames'],result['sessions']),(6,2))

    def test_split_and_rejected_picture(self):
        self.assertEqual(list(section([(40,8),(100,8),(200,1)],6,11)),[(46,2),(100,8),(200,1)])
        with self.assertRaises(ValueError):
            list(section([(40,8),(100,8)],6,11))
        self.assertEqual(self.call('decoder_open'),0)
        self.cpu.mem_write(DATA,b'not a frame')
        self.assertNotEqual(self.call('decoder_step',DATA,11,PLANES),0)
        self.assertEqual(self.host.decoded,0)
        self.assertEqual(self.call('decoder_close'),0)
        self.assertFalse(self.allocated)
        self.assertRaises(ValueError,self.host.finish)

    def test_reject_regions(self):
        self.assertRaises(ValueError, ranges,self.guest,0x800000-4,8,True)
        self.assertRaises(ValueError, ranges,self.guest,0xfffffffc,8,True)
        self.assertRaises(ValueError, disjoint,[(40,4)],[(42,4)])
        self.assertRaises(ValueError, VideoDevice,self.guest,replace(self.fixture,anchor=1234))
        self.cpu.mem_write(0x4010,pack('<I',0x400000|0x8c02))
        self.assertRaises(ValueError, ranges,self.guest,ARENA,16,True)
        self.cpu.mem_write(0x4010,pack('<I',0))
        self.assertRaises(ValueError, ranges,self.guest,ARENA,16,True)

    def test_lease_and_errors(self):
        guest = Planar()
        with ThreadPoolExecutor(1) as pool:
            self.assertRaises(RuntimeError,pool.submit(guest.frame,b'').result)
        self.assertRaises(ValueError,guest.frame,b'')
        self.assertRaises(RuntimeError,guest.frame,b'x')
        self.assertRaises(ValueError,guest.close)

    def test_opaque_data_rejected(self):
        guest = Planar()
        with self.assertRaises((av.FFmpegError,ValueError)):
            guest.frame(b'invalid')
        self.assertTrue(guest.failed)
