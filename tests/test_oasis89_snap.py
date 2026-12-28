"""Compare CE abort evidence and exception vectors with and without native read groups."""
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from unicorn import Uc, UcError, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_SPSR
from gd13my_arm import DATA_ABORT, PREFETCH_ABORT, GuestExceptions, Translation
from oasis89_snap import (Snapshots, RM, UC_ARM_REG_SP, UC_ARM_REG_PC, UC_ARM_REG_CPSR,
                          UC_ARM_REG_LR, uclib)


def run(trap, enabled, change=False):
    c = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    handler = GuestExceptions(c, deliver=True)
    if enabled:
        handler.snapshots = Snapshots(c)
    c.mem_map(0x2000, 4096)
    # arm STR r1,[r0] or a failing instruction fetch
    c.mem_write(0x2000, bytes.fromhex('001080e5'))
    def translate(cpu, address):
        if trap == DATA_ABORT and address == 0xf100afac:
            return Translation(0x2000, 0xc02)
        return Translation(None, 0, fault_status=5)
    state = []
    with patch('gd13my_arm.translate', side_effect=translate):
        for i in range(7):
            for reg, value in [(UC_ARM_REG_CPSR, 0x10), (UC_ARM_REG_PC, 0xf100afac),
                               (UC_ARM_REG_LR, 0x4002e840), (UC_ARM_REG_SP, 0x7000),
                               (RM[0], 0x90000000), (RM[1], 0xff002300), (RM[3], i if change else 3)]:
                c.reg_write(reg, value)
            handler.interrupt(c, trap, None)
            state.append(([c.reg_read(r) for r in (UC_ARM_REG_CPSR, UC_ARM_REG_PC,
                                                    UC_ARM_REG_LR, UC_ARM_REG_SPSR)],
                          c.cpr_read(15, 0, 5, 0, 0 if trap == DATA_ABORT else 1, 0, False),
                          handler.consecutive_aborts, handler.prefetch_return, handler.last_abort))
            if handler.stopped:
                break
    return list(handler.events), state


class Compare(unittest.TestCase):
    def test_live_delivery_and_cutoff(self):
        for fault, n in ((PREFETCH_ABORT, 5), (DATA_ABORT, 2)):
            expected = run(fault, False)
            self.assertEqual(run(fault, True), expected)
            events, states = expected
            self.assertEqual(len(events), n)
            self.assertIn('delivered_vector', events[0])
            self.assertEqual(events[-1]['delivery_stopped'], 'repeated_abort')
            self.assertEqual(states[0][0][0] & 31, 0x17)
            self.assertEqual(states[0][1], 5 if fault == PREFETCH_ABORT else 0x805)

    def test_real_argument_changes(self):
        result = run(PREFETCH_ABORT, True, True)
        self.assertEqual(result, run(PREFETCH_ABORT, False, True))
        self.assertEqual([int(e['arguments'][3], 16) for e in result[0]], list(range(7)))

    def test_owners(self):
        a, b = [Uc(UC_ARCH_ARM, UC_MODE_ARM) for _ in range(2)]
        group = Snapshots(a)
        self.assertRaises(ValueError, group.context, b)
        group.prefetch(a)
        with ThreadPoolExecutor(max_workers=1) as pool:
            self.assertRaises(RuntimeError, pool.submit(group.prefetch, a).result)
        a.reg_write(RM[0], 0xffffffff)
        self.assertEqual(group.prefetch(a)[1], 0xffffffff)
        a.reg_write(RM[0], 0)
        self.assertEqual(group.prefetch(a)[1], 0)

    def test_errors_never_reuse_buffer(self):
        a = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        with patch.object(uclib, 'uc_reg_read_batch', side_effect=[1, 1]):
            group = Snapshots(a)
            for _ in range(2):
                self.assertRaises(UcError, group.context, a)
