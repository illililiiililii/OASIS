"""Exercise native IRQ scheduling with a real isolated ARM register file."""
import ctypes as c
from random import Random
from struct import pack_into
from types import SimpleNamespace
from unittest import TestCase

from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM
from gd13my_block_clock import BLOCK_HOOK,NO_DEADLINE
from check94_gate import Owner,Gate,GpTimer,OmapIntc,BlockClock,UC_ARM_REG_CPSR,library,emu


class NativeBoard(TestCase):
    def setUp(self):
        self.lib=library()
        self.clock=BlockClock.__new__(BlockClock)
        self.clock.prefetch_pc=NO_DEADLINE
        self.passed=[]
        self.fallback=BLOCK_HOOK(lambda cpu,pc,size,clock:self.passed.append(pc))
        self.clock.service=self.fallback
        self.timer=GpTimer(lambda:self.clock.units*emu.TIMER_HZ//emu.VIRTUAL_CPU_UNITS_PER_SECOND)
        self.cpu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
        self.board=SimpleNamespace(cpu=self.cpu,_native_clock=self.clock,
                                   irq_controller=OmapIntc({37:self.timer}),irq_poll_at=1024,next_poll_units=65536)
        self.owner=Owner(self.board,False)
        self.g=self.owner.state
        self.assertTrue(self.lib.begin94(c.byref(self.g),c.sizeof(Gate),c.sizeof(BlockClock)))
        self.addCleanup(self.close_owner)

    def close_owner(self):
        self.assertTrue(self.lib.finish94(c.byref(self.g)))
        self.assertEqual(c.cast(self.clock.service,c.c_void_p).value,c.cast(self.fallback,c.c_void_p).value)

    def dispatch(self):
        self.passed.clear()
        self.clock.service(self.cpu._uch,0x10000,4,c.byref(self.clock))
        return bool(self.passed)

    def arm(self):
        self.board.irq_poll_at=self.clock.service_at=1024
        self.owner.empty=True
        self.owner.arm()
        self.assertEqual(self.g.armed,1)

    def test_timer_latches_and_wrap(self):
        rand=Random(94)
        for i in range(3500):
            self.timer.data[0x18]=0
            self.timer.data[0x24]=0x41 if i%11 else 1
            self.timer.data[0x1c]=i&1
            self.clock.units=rand.randrange(1024,65536)
            self.timer.epoch=rand.randrange(4) if i%13 else None
            pack_into('<I',self.timer.data,0x28,rand.randrange(0xffffff00,1<<32))
            self.timer.previous=rand.randrange(0xffffff00,1<<32)
            pack_into('<I',self.timer.data,0x38,rand.randrange(0xffffff00,1<<32))
            self.arm()
            masked=i%5==0
            self.cpu.reg_write(UC_ARM_REG_CPSR,0x93 if masked else 0x13)
            if not masked:
                self.timer.irq_pending()
            expected=self.timer.previous
            changed=bool(self.timer.data[0x18]&1)
            self.assertEqual(self.dispatch(),changed)
            if not changed:
                self.owner.sync()
                self.assertEqual(self.board.irq_poll_at,self.clock.units+1024)
                self.assertEqual(self.clock.service_at,min(self.board.irq_poll_at,65536))
                self.assertEqual(expected,self.timer.previous)
            self.owner.invalidate()
        self.assertGreater(self.g.crossings,0)
        self.assertGreater(self.g.masked,0)
        self.assertEqual(self.g.checked,3500)

    def test_deadlines_and_watches(self):
        self.arm()
        for field,value in [('units',65536),('watch_vfp',1),('prefetch_pc',0x10000),
                            ('service_at',1023),('units',1000)]:
            self.clock.units=1024
            old=getattr(self.clock,field)
            setattr(self.clock,field,value)
            self.assertTrue(self.dispatch())
            setattr(self.clock,field,old)
        self.assertFalse(self.g.checked)
        self.clock.units=1024
        self.g.shadow=1
        self.assertTrue(self.dispatch())
        self.assertTrue(self.g.predicted)
        self.assertEqual(self.clock.service_at,1024)
        self.assertEqual(self.g.irq,2048)

    def test_deferred_publication_and_interrupt(self):
        self.cpu.reg_write(UC_ARM_REG_CPSR,0x13)
        self.timer.epoch=0
        self.arm()
        for n in range(1,31):
            self.clock.units=n*1024
            self.assertFalse(self.dispatch())
        self.owner.invalidate()
        self.assertEqual(self.timer.previous,self.timer.counter())
        self.assertEqual(self.board._service_at,31*1024)
        self.assertEqual(self.board.irq_poll_at,31*1024)
        self.clock.units=31*1024
        self.assertTrue(self.dispatch())
        self.assertEqual(self.g.negative,30)
