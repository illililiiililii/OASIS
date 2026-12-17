"""Fault injection is bounded and never changes unrelated synthetic input."""
import unittest
from pathlib import Path
from gd13my_mmio import TouchController
from oasis_calibration_fault import DropOneContactBurst, isolated_retry_allowed
from oasis_calibration_image_compare import compare


class CalibrationFault(unittest.TestCase):
    def test_only_one_target_burst_is_dropped(self):
        touch = TouchController()
        fault = DropOneContactBurst()
        touch.submit(400, 240, True)
        first = touch.pending
        self.assertEqual(fault.apply(first), first)
        for _ in range(34):
            touch.submit(160, 96, True)
            self.assertEqual(fault.apply(touch.pending), 0)
        touch.submit(160, 96, False)
        self.assertEqual(fault.apply(touch.pending), 0)
        self.assertEqual(fault.dropped, 35)
        touch.submit(160, 96, True)
        self.assertEqual(fault.apply(touch.pending), touch.pending)
        self.assertEqual(fault.apply(0x12345678), 0x12345678)

    def test_isolated_retry_requires_confirmed_fault_and_quiescent_same_target(self):
        state = dict(dropped=35, pending=False, queue_empty=True, held=None,
                     visible=(160, 96), visited={(400, 240), (160, 96)}, already_retried=False)
        self.assertTrue(isolated_retry_allowed(**state))
        for name, value in (('dropped', 34), ('pending', True), ('queue_empty', False),
                            ('held', (160, 96, True)), ('visible', (640, 96)),
                            ('visited', {(400, 240)}), ('already_retried', True)):
            with self.subTest(name=name):
                self.assertFalse(isolated_retry_allowed(**(state | {name: value})))

    def test_saved_fault_screen_and_partial_retry_screen_are_distinct(self):
        data = (Path(__file__).resolve().parents[1] /
                'docs/research/gd13my-hardware-acceleration/terra-fast-viewer')
        fault = data / 'cal-fault-drop-1.png'
        prior = data / 'main-idlefix-cached-2.png'
        retry = data / 'cal-fault-retry-1.png'
        identical = compare(prior, fault)
        self.assertTrue(identical['identical_pixels'])
        self.assertTrue(identical['candidate_targets']['96'])
        changed = compare(fault, retry)
        self.assertFalse(changed['identical_pixels'])
        self.assertFalse(changed['candidate_targets']['96'])
        self.assertTrue(changed['candidate_targets']['132'])


if __name__ == '__main__':
    unittest.main()
