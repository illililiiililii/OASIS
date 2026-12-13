import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from check_gd13my_scan_rear import EVENTS, analyze, trace


class ScanRearTest(unittest.TestCase):
    def setUp(self):
        self.cycle = b'\r\n'.join(EVENTS.values())

    def test_periodic_micom(self):
        reverse = EVENTS['reverse']
        raw = EVENTS['release'] + self.cycle.replace(reverse, reverse * 2)
        self.assertEqual(trace(raw)['off'], len(raw))

    def test_never_splice_across_scans(self):
        for token in list(EVENTS.values())[1:]:
            with self.subTest(token=token), self.assertRaises(ValueError):
                trace(self.cycle.replace(token, b'') + self.cycle)

    def test_reject_cancel_and_premature_stop(self):
        for marker in (b'REQ_SETSCAN _ SCAN STOP', EVENTS['ended'], EVENTS['reverse']):
            with self.subTest(marker=marker), self.assertRaises(ValueError):
                trace(self.cycle.replace(EVENTS['media'], marker + EVENTS['media']))

    def test_truncated(self):
        for end in (0, 1, len(self.cycle) - 1):
            with self.assertRaises(ValueError):
                trace(self.cycle[:end])

    def test_poll_bounds(self):
        with tempfile.TemporaryDirectory() as directory:
            serial = Path(directory) / 'unit.serial.log'
            serial.write_bytes(self.cycle)
            samples = Path(directory) / 'unit.rear.jsonl'
            marks = trace(self.cycle)
            def write(offsets):
                samples.write_text(''.join(json.dumps(dict(uart=n, host=i)) + '\n'
                                           for i, n in enumerate(offsets)))
            write([0, *marks.values()])
            self.assertEqual(analyze(serial)['host_seconds_reverse_to_state13'], [2, 4])
            for offsets in ([0, 10], [1, 0, len(self.cycle)], [0, len(self.cycle) + 1]):
                write(offsets)
                with self.assertRaises(ValueError):
                    analyze(serial)
