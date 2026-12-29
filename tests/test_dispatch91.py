"""Compare the original .061 IRQ path and the manual desktop, without a phone."""
from collections import Counter
from contextlib import ExitStack
from types import SimpleNamespace
import unittest
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_CPSR, UC_ARM_REG_SPSR, UC_ARM_REG_LR
from emulate_gd13my import KernelRun, NO_DEADLINE
from gd13my_block_clock import BlockClock
from gd13my_mmio import GpTimer, OmapIntc, EmptyI2c, EmptyMcSpi, OmapGpio, OmapUart
from oasis89_cp import address_registers, scalar_registers, scalar_writes
from oasis91_dispatch import service_desktop


class Sample(KernelRun):
    def __init__(self, fast):
        self.cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        self.fn = service_desktop if fast else KernelRun.service_block
        self._native_clock = BlockClock.__new__(BlockClock)
        self._native_clock.prefetch_pc = NO_DEADLINE
        self.guest_exceptions = SimpleNamespace(prefetch_return=None, vfp_retries={})
        self.virtual_timer = True
        self.irq_poll_at = 0
        self.next_poll_units = 4096
        self.irq_counts = Counter()
        self.devices_polled = 0
        self.timer = GpTimer(self.clock_ticks)
        self.timer.write(0x24,4,65)
        self.timer.write(0x1c,4,1)
        self.timer.write(0x38,4,19)
        self.irq_controller = OmapIntc({37:self.timer, 56:EmptyI2c(), 66:EmptyMcSpi(),
                                       72:OmapUart(), 29:OmapGpio(1), 0:EmptyI2c()})
        self.irq_controller.masks[:] = [0]*3
        self.cpu.reg_write(UC_ARM_REG_CPSR,0x13)

    def poll_devices(self, cpu):
        self.devices_polled += 1
        self.next_poll_units = self.clock_units + 131072

    def state(self):
        c = self._native_clock
        return (self.clock_units, self.irq_poll_at, self.next_poll_units, self._service_at,
                c.service_at, c.prefetch_pc, c.watch_vfp, self.irq_controller.active,
                tuple(self.irq_counts.items()), self.timer.previous, bytes(self.timer.data[0x18:0x40]),
                self.devices_polled, tuple(self.cpu.reg_read(i) for i in
                    (UC_ARM_REG_PC, UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_SPSR)))

    def install(self, stack):
        for context in (address_registers, scalar_registers, scalar_writes):
            stack.enter_context(context(self.cpu))

    def step(self, units):
        self._native_clock.units = units
        self.fn(self,self.cpu,0x10000,4,None)


class Dispatch(unittest.TestCase):
    def test_irqs_masks_and_rearm(self):
        a,b = Sample(False),Sample(True)
        with ExitStack() as stack:
            for r in (a,b):
                r.install(stack)
            for n in range(1800):
                for r in (a,b):
                    bank = r.irq_controller
                    if n%11==3:
                        bank.write(0x48,4,1)
                        r.cpu.reg_write(UC_ARM_REG_CPSR,0x13)
                        r.timer.write(0x18,4,1)
                        r.timer.write(0x38,4,(r.timer.counter()+2)&0xffffffff)
                    if n%47==5:
                        r.cpu.reg_write(UC_ARM_REG_CPSR,0x93)
                    if n%29==2:
                        bank.write(0x8c,4,1)
                    if n%29==7:
                        bank.write(0x88,4,1)
                    bank.sources[0].data[4] = bank.sources[0].data[8] = 2 if n%29<12 else 0
                    if n%37==2:
                        r.guest_exceptions.prefetch_return=(0x20000,0,0)
                    if n%37==5:
                        r.guest_exceptions.prefetch_return=None
                    if n%53==9:
                        r.guest_exceptions.vfp_retries[0x20000] = set()
                    if n%53==13:
                        r.guest_exceptions.vfp_retries.clear()
                    r.step(n*729)
                self.assertEqual(a.state(),b.state(),n)
        self.assertTrue(a.irq_counts[0] and a.irq_counts[37] and a.devices_polled)

    def test_reference_fallback(self):
        for attr, value in [('next_poll_units',None),('irq_controller',None),('virtual_timer',False)]:
            a,b = Sample(False),Sample(True)
            for r in (a,b):
                r._service_at = 0
                setattr(r,attr,value)
                r.step(3100)
            self.assertEqual(a._native_clock.service_at,b._native_clock.service_at)
            self.assertEqual(a.irq_poll_at,b.irq_poll_at)
