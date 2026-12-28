import unittest
from collections import Counter
from random import Random
from types import SimpleNamespace
from unittest.mock import patch

from unicorn import UC_ARCH_ARM, UC_MODE_ARM, Uc, UcError
from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_SPSR, UC_ARM_REG_PC, UC_ARM_REG_LR
from emulate_gd13my import KernelRun
from oasis89_poll import reader


class Intc:
    next_irqs = ()
    active = None
    calls = 0

    def pending(self):
        self.calls += 1
        return self.next_irqs


def setup():
    return SimpleNamespace(cpu=Uc(UC_ARCH_ARM, UC_MODE_ARM), clock_units=0,
                           irq_poll_at=0, irq_controller=Intc(), irq_counts=Counter())


class Poll(unittest.TestCase):
    def test_epochs_and_vectors(self):
        rng = Random(2089)
        a, b = setup(), setup()
        poll = reader(b)
        regs = (UC_ARM_REG_CPSR, UC_ARM_REG_SPSR, UC_ARM_REG_PC, UC_ARM_REG_LR)
        def state(run):
            return (run.irq_poll_at, run.irq_controller.active, run.irq_controller.calls,
                    run.irq_counts, [run.cpu.reg_read(r) for r in regs])
        for i in range(8192):
            gap = rng.choice([0, 1, 512, 1023, 1024, 1025, 1000000])
            addr = 4 * rng.getrandbits(30)
            irq = rng.choice([None, None, 0, 24])
            sources = rng.choice([[], [0], [37, 24], [92, 93]])
            cpsr = 0x13 | (rng.getrandbits(4) << 28) | (rng.getrandbits(3) << 5)
            for run in (a, b):
                run.clock_units += gap
                run.cpu.reg_write(UC_ARM_REG_CPSR, cpsr)
                run.irq_controller.active = irq
                run.irq_controller.next_irqs = sources
            KernelRun.poll_irq(a, a.cpu, addr)
            poll(b.cpu, addr)
            self.assertEqual(state(a), state(b), i)
        self.assertGreater(sum(a.irq_counts.values()), 700)
        with self.assertRaises(ValueError):
            poll(a.cpu, 0)

    def test_read_failure_not_treated_as_clear_mask(self):
        guest = setup()
        with patch('oasis89_poll.uclib.uc_reg_read', return_value=15):
            poll = reader(guest)
            with self.assertRaises(UcError):
                poll(guest.cpu, 0)
        self.assertEqual(guest.irq_controller.calls, 0)
