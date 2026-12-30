"""Per-range register reads must never turn into a page or permission cache."""
from concurrent.futures import ThreadPoolExecutor
from struct import pack
from types import SimpleNamespace
import unittest

from host92_video import ranges
from range96_pc import RangeRegisters


class Tables:
    def __init__(self):
        self.regs={(1,0):1,(2,0):0x4000,(2,1):0x8000,(2,2):0,(3,0):1}
        self.cpsr=0x10
        self.words={0x4004:0x10001}
        for i in range(256):
            self.words[0x10000+i*4]=0x200032+i*4096
        self.calls=[]
        self.reads=[]

    def cpr_read(self,cp,opc1,crn,crm,opc2,sec,wide):
        self.calls.append((crn,opc2))
        return self.regs[crn,opc2]

    def reg_read(self,key):
        return self.cpsr

    def mem_read(self,address,size):
        self.reads.append((address,size))
        return pack('<I',self.words[address])


class Mapping(unittest.TestCase):
    def setUp(self):
        self.cpu=Tables()
        self.guest=SimpleNamespace(cpu=self.cpu,contains_ram=lambda p,n: 0x200000<=p<p+n<=0x400000)

    def read(self,group=True,write=True):
        return ranges(self.guest,0x100001,65536,write,group=group)

    def test_every_word_read_and_current_permissions(self):
        normal=self.read(False)
        prior=self.cpu.reads
        self.assertEqual(len(prior),34)
        self.assertEqual(len(self.cpu.calls),17*5)
        self.cpu.reads=[]
        self.cpu.calls=[]
        self.assertEqual(self.read(),normal)
        self.assertEqual(self.cpu.reads,prior)
        self.assertEqual(len(self.cpu.calls),8)
        old=self.cpu.words[0x10010]
        for descriptor in (0,old|512,0x100032,0x200002):
            self.cpu.words[0x10010]=descriptor
            for group in (False,True):
                self.assertRaises(ValueError,self.read,group)
        self.cpu.words[0x10010]=0x320032
        self.assertEqual(self.read(),self.read(False))
        self.assertNotEqual(self.read(),normal)
        self.cpu.regs[3,0]=0
        self.assertRaises(ValueError,self.read)

    def test_table_can_change_during_mapping(self):
        def changed(pa,n):
            self.cpu.words[0x10010]=0
            return True
        self.guest.contains_ram=changed
        self.assertRaises(ValueError,self.read)
        self.assertIn((0x10010,4),self.cpu.reads)

    def test_changes_rejected_before_return(self):
        for key in (*self.cpu.regs,None):
            if key==(2,1):
                self.cpu.regs[2,2]=1
            def drift(pa,n):
                if key is None:
                    self.cpu.cpsr=0x13
                else:
                    self.cpu.regs[key]|=0x80000000
                return True
            self.guest.contains_ram=drift
            with self.assertRaisesRegex(RuntimeError,'CPU state changed'):
                self.read()
            self.cpu=Tables()
            self.guest.cpu=self.cpu

    def test_crossing_ttbr_split_and_section_permissions(self):
        c=self.cpu
        c.regs[2,2]=1
        c.words[0x4000+2047*4]=0x200c02
        c.words[0x8000+2048*4]=0x300c02
        for group in (False,True):
            self.assertEqual(ranges(self.guest,0x7fff8000,65536,True,group=group),[[0x2f8000,65536]])
        c.words[0x8000+2048*4]|=1<<15
        for group in (False,True):
            self.assertRaises(ValueError,ranges,self.guest,0x7fff8000,65536,True,group=group)

    def test_thread_and_lifetime(self):
        view=RangeRegisters(self.cpu)
        with ThreadPoolExecutor(max_workers=1) as pool:
            self.assertRaises(RuntimeError,pool.submit(view.mem_read,0x4004,4).result)
        view.finish(self.cpu.cpsr)
        self.assertRaises(RuntimeError,view.mem_read,0x4004,4)
        self.assertRaises(RuntimeError,view.finish,self.cpu.cpsr)
