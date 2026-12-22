"""Check the archived camera intervals and reject ambiguous or missing samples."""
import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from oasis52_focus import ROOT, windows


class FocusTrace(unittest.TestCase):
    def test_arrivals(self):
        for trial, expected in [
            ('cadence', [(1, 11, 1288, 82891, 0, 1160, 1531, 3, 15, 304.4),
                         (2, 32, 2951, 35187, 0, 471, 1220, 3, 36, 179.0)]),
            ('recover51', [(1, 37, 3445, 34071, 0, 476, 890, 3, 41, 216.3)]),
        ]:
            original = json.loads((ROOT / (trial + '.json')).read_bytes())
            with self.subTest(trial=trial):
                self.assertEqual(list(windows(original)), expected)
            for fault in ('clock', 'clear', 'start', 'gap'):
                with self.subTest(trial=trial, fault=fault):
                    data = copy.deepcopy(original)
                    rows = data['events']
                    if fault == 'clock':
                        rows[1][0] = -1
                    elif fault == 'clear':
                        data['clear'] = []
                    elif fault == 'start':
                        data['events'] = [r for r in rows if r[2:5] != [1, 3, 0x8001]]
                    else:
                        data['events'] = [r for r in rows if r[8] != expected[0][1] + 1]
                    with self.assertRaises(ValueError):
                        list(windows(data))


if __name__ == '__main__':
    unittest.main()
