from types import SimpleNamespace
import unittest
from unittest.mock import patch
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_LR, UC_ARM_REG_PC

from oasis_fat_sleep_trace import CALL, RETURN, EXPECTED, SleepTrace


class SleepObservation(unittest.TestCase):
    def setUp(self):
        self.owner = 'target'
        self.mapping_wrong = False
        target = {'first_cluster': 322478, 'target_fsd_read_scope': True, 'status': 0,
                  'owner_id': 0, 'host_start': 1.0, 'host_end': 9.0}
        clean = {'halted': False, 'errors': 0, 'dropped': 0, 'unmatched': 0, 'pending': 0}
        self.extent = SimpleNamespace(open={('target', 123): [(322478, 1, 1.0, 0, False,
                                                               {'target_scope': True}, None)]},
                                      owner_ids={'target': 0}, report=lambda: dict(clean, records=[target]))
        read_row = {'owner_id': 0, 'succeeded': True, 'host_start': .5, 'host_end': 9.5}
        self.read = SimpleNamespace(context_info=lambda owner, obj: {'target_scope': owner == 'target'},
                                    report=lambda: dict(clean, verified_opens=1, records=[read_row]))
        self.cpu = SimpleNamespace(reg_read=lambda reg: 2000)
        self.tick = 10
        self.trace = SleepTrace(self.cpu, lambda: self.tick, self.extent, self.read, now=lambda: self.tick / 10)
        self.patches = [patch('oasis_fat_sleep_trace.owner_token', side_effect=lambda cpu: self.owner),
                        patch('oasis_fat_sleep_trace.translate', side_effect=self.translate),
                        patch('oasis_fat_sleep_trace.translated_instruction',
                              side_effect=lambda cpu, mapping: EXPECTED[mapping.pc][1])]
        for p in self.patches: p.start()
        self.addCleanup(lambda: [p.stop() for p in reversed(self.patches)])
        self.trace.validate_sites()

    def translate(self, cpu, pc):
        physical = EXPECTED[pc][0] + (4096 if self.mapping_wrong else 0)
        return SimpleNamespace(physical=physical, pc=pc)

    def call(self, pc):
        self.trace._callback(self.cpu, pc, 4, None)
        self.tick += 10

    def test_valid_zero_and_normal_pair(self):
        self.assertTrue(self.trace.report()['valid'])
        self.call(CALL)
        self.call(RETURN)
        report = self.trace.report()
        self.assertTrue(report['valid'])
        self.assertEqual((report['starts'], report['ends'], report['target_site_checks']), (1, 1, 1))
        self.assertEqual(report['records'][0]['end_ticks'] - report['records'][0]['start_ticks'], 10)

    def test_other_owner_is_not_attributed(self):
        self.owner = 'other'
        self.call(CALL)
        self.assertTrue(self.trace.report()['valid'])
        self.assertEqual(self.trace.report()['other_owner_ignored'], 1)

    def test_same_va_other_physical_mapping_invalidates(self):
        self.mapping_wrong = True
        self.call(CALL)
        self.assertFalse(self.trace.report()['valid'])
        self.assertEqual(self.trace.report()['errors'], 1)

    def test_unmatched_return_invalidates(self):
        self.call(RETURN)
        self.assertFalse(self.trace.report()['valid'])
        self.assertEqual(self.trace.report()['unmatched'], 1)

    def test_termination_during_sleep_invalidates(self):
        self.call(CALL)
        self.assertFalse(self.trace.report()['valid'])
        self.assertEqual(self.trace.report()['pending'], 1)

    def test_unicorn_code_hooks_observe_call_and_return(self):
        def run(enabled):
            cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
            cpu.mem_map(0xc02ce000, 0x1000)
            cpu.mem_map(0xc02d4000, 0x1000)
            for pc, (_, opcode) in EXPECTED.items():
                cpu.mem_write(pc, opcode.to_bytes(4, 'little'))
            cpu.mem_write(0xc02d40fc, bytes.fromhex('1eff2fe1'))  # synthetic Sleep returns immediately
            cpu.reg_write(UC_ARM_REG_R0, 2000)
            trace = SleepTrace(cpu, lambda: 10, self.extent, self.read, now=lambda: 1.0)
            if enabled:
                trace.attach()
                trace.validate_sites()
            cpu.hook_add(UC_HOOK_CODE, lambda engine, address, size, data: engine.emu_stop(),
                         begin=RETURN, end=RETURN)
            cpu.emu_start(CALL, RETURN + 4, count=10)
            return tuple(cpu.reg_read(reg) for reg in (UC_ARM_REG_R0, UC_ARM_REG_LR, UC_ARM_REG_PC)), trace.report()
        baseline, _ = run(False)
        observed, report = run(True)
        self.assertEqual(baseline, observed)
        self.assertTrue(report['valid'])
        self.assertEqual((report['starts'], report['ends']), (1, 1))
