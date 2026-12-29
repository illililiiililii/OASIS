"""Compare actual ARM register and descriptor reads, including faults and repeat limits."""
from concurrent.futures import ThreadPoolExecutor
from struct import pack
import unittest

from gd13my_arm import (DATA_ABORT, PREFETCH_ABORT, GuestExceptions, UC_ARM_REG_LR,
                         UC_ARM_REG_SP, UC_ARM_REG_SPSR)
from oasis92_walk import Walk, BINARY
from test_oasis89_cp import machine, put, cp15, PC, PSR, RM


def core():
    c = machine()
    put(c,2,2,1)
    put(c,2,0,0x4000)
    put(c,2,1,0x8000)
    put(c,3,0,0x55555555)
    put(c,1,0,cp15(c,1)|1)
    c.mem_write(0xd400,pack('<I',0xe5801000))
    return c


def deliver(observer, trap, different):
    c = core()
    h = GuestExceptions(c, True)
    if observer:
        h.snapshots = Walk(c,compare=True)
    if trap == DATA_ABORT:
        c.mem_write(0xa000,pack('<I',0xc02))
    states = []
    for i in range(7):
        for r,v in [(PSR,0x10),(PC,0x8000d400),(UC_ARM_REG_LR,0x7004),(UC_ARM_REG_SP,0x7000),
                    (RM[0],0x90000000),(RM[1],0xff002300),(RM[3],i if different else 3)]:
            c.reg_write(r,v)
        h.interrupt(c,trap,None)
        states.append(([c.reg_read(r) for r in (PSR,PC,UC_ARM_REG_LR,UC_ARM_REG_SPSR)],
                       cp15(c,5,int(trap==PREFETCH_ABORT)), h.consecutive_aborts,
                       h.prefetch_return,h.last_abort))
        if h.stopped:
            break
    return list(h.events),states


@unittest.skipUnless(BINARY.is_file(), 'build the local Windows reader via tests/build92_walk.ps1')
class Descriptor(unittest.TestCase):
    def test_live_changes(self):
        c = core()
        w = Walk(c,compare=True)
        for ctrl in (1,17,33,2,3,4,5,6,7,0):
            put(c,2,2,ctrl)
            for va in (0xd400,0x8000d400,0x8020d400):
                for l1 in (0,0x1000c02,0xc02,0x40002,3,0xb001,0x10001):
                    for l2 in (0,1,0xd032,0xe033):
                        for base in (0x4000,0xa000):
                            c.mem_write(base,pack('<I',l1))
                        c.mem_write(0xb034,pack('<I',l2))
                        c.reg_write(PC,va)
                        w.instruction(c)
                        c.reg_write(PSR,c.reg_read(PSR)|32)
                        self.assertIsNone(w.instruction(c)[-1])
        self.assertEqual(w.checked,1680)
        put(c,1,0,cp15(c,1)&~1)
        self.assertIsNone(w.instruction(c)[3])

    def test_live_instruction(self):
        c = core()
        w = Walk(c,compare=True)
        c.mem_write(0xa000,pack('<I',0xb001))
        c.mem_write(0xb034,pack('<I',0xd032))
        c.reg_write(PC,0x8000d400)
        self.assertEqual(w.instruction(c)[-1],0xe5801000)
        c.mem_write(0xd400,bytes(4))
        self.assertEqual(w.instruction(c)[-1],0)
        c.mem_write(0xb034,bytes(4))
        self.assertEqual(w.instruction(c)[3].fault_status,7)

    def test_exception_cutoff(self):
        for trap, cutoff in ((PREFETCH_ABORT,5),(DATA_ABORT,2)):
            for change in (False,True):
                before = deliver(False,trap,change)
                self.assertEqual(before,deliver(True,trap,change))
                if not change:
                    self.assertEqual(len(before[0]),cutoff)
                    self.assertEqual(before[0][-1]['delivery_stopped'],'repeated_abort')

    def test_owner(self):
        c = core()
        w = Walk(c)
        with ThreadPoolExecutor(max_workers=1) as pool:
            self.assertRaises(RuntimeError,pool.submit(w.instruction,c).result)
        self.assertRaises(RuntimeError,w.instruction,core())
        w.active = True
        self.assertRaises(RuntimeError,w.instruction,c)
