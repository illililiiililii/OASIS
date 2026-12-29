"""Full ARM page checks. No USB, display or live device involved."""
from concurrent.futures import ThreadPoolExecutor
from struct import pack
from types import SimpleNamespace
import unittest

from unicorn import Uc, UC_MODE_ARM, UC_ARCH_ARM

from gd13my_arm import cp15, translate
from host92_video import ranges, INPUT, OUTPUT
from page92_pc import Pages
import test_color92


def update(cpu,register,value,opcode=0):
    cpu.cpr_write(15,0,register,0,opcode,0,False,value)


def example():
    cpu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    cpu.mem_map(0,0x800000)
    update(cpu,2,0x4000)
    update(cpu,3,1)
    update(cpu,1,cp15(cpu,1)|1)
    for i in range(8):
        cpu.mem_write(0x4000+4*i,pack('<I',i*0x100000|0xc02))
    return SimpleNamespace(cpu=cpu,contains_ram=lambda p,n:0x100000<=p<p+n<=0x800000)


def table(cpu):
    for section in (4,5):
        # Non-contiguous, one-to-one pages with a boundary at 5 MiB.
        base=0x10000+section*1024
        cpu.mem_write(0x4000+4*section,pack('<I',base|1))
        for i in range(256):
            cpu.mem_write(base+4*i,pack('<I',section*0x100000+((i*97)%256)*4096+0x32))


class Read(unittest.TestCase):
    def setUp(self):
        self.guest=example()
        self.cpu=self.guest.cpu
        self.reader=Pages(self.cpu)

    def test_descriptors(self):
        cpu=self.cpu
        for l1 in [0,1,2,3,0x40002,0x410002,0xdead9001,0x11001]:
            cpu.mem_write(0x4010,pack('<I',l1))
            for l2 in [0,1,2,3,0xfff00032,0x403833,0x408012,0x500222]:
                cpu.mem_write(0x11000,pack('<I',l2))
                for va in [0,0x400000,0x400ffe,0x405010,0x7fffff,0x80000000,0xffffffff]:
                    self.assertEqual(self.reader.resolve(cpu,va),translate(cpu,va))
        update(cpu,1,cp15(cpu,1)&~1)
        self.assertIsNone(self.reader.resolve(cpu,0x420010))
        update(cpu,1,cp15(cpu,1)|1)
        update(cpu,2,0x4000,1)
        update(cpu,2,1,2)
        for va in (0,0x400000,0x80100000):
            self.assertEqual(self.reader.resolve(cpu,va),translate(cpu,va))

    def test_live_mapping_and_permissions(self):
        cpu=self.cpu
        table(cpu)
        def probe(reader):
            return ranges(self.guest,0x400010,INPUT+OUTPUT,True,pages=reader)
        ref=probe(None)
        self.assertEqual(probe(self.reader),ref)
        self.assertGreater(len(ref),256)
        for value in (0,0x1001,0x401002,0x401232,0xaffff032):
            cpu.mem_write(0x11400+4*5,pack('<I',value))
            for reader in (None,self.reader):
                self.assertRaises(ValueError,probe,reader)
        cpu.mem_write(0x11400+4*5,pack('<I',0x604032))
        self.assertNotEqual(probe(self.reader),ref)
        self.assertEqual(probe(self.reader),probe(None))
        update(cpu,3,0)
        self.assertRaises(ValueError,probe,self.reader)
        update(cpu,3,1)
        self.assertEqual(probe(self.reader),probe(None))

    def test_wrong_cpu_or_thread(self):
        self.assertRaises(RuntimeError,self.reader.resolve,example().cpu,1234)
        with ThreadPoolExecutor(1) as pool:
            self.assertRaises(RuntimeError,pool.submit(self.reader.resolve,self.cpu,0x401000).result)
        for va in (None,True,-1,2**32):
            self.assertRaises(ValueError,self.reader.resolve,self.cpu,va)


class Pipeline(test_color92.Packed):
    def setUp(self):
        super().setUp()
        from host92_video import VideoDevice
        self.host=VideoDevice(self.guest,self.fixture,color=True,packed=True,page_trial=True)
        self.assertRaises(ValueError,VideoDevice,self.guest,self.fixture,desktop=True,
                          color=True,packed=True,direct_desktop=True,page_trial=True)
