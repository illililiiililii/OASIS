import json
import unittest
from pathlib import Path
from oasis78_composite import explain


class CameraTrace(unittest.TestCase):
    def setUp(self):
        path=Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis78/composition.json'
        self.rows=json.loads(path.read_bytes())

    def test_late_numbers_cannot_pass_initial_check(self):
        r=explain(self.rows)
        self.assertEqual((r['masked_edges'],r['unverified_edges']),(40,6))
        self.assertEqual((r['first_seq'],r['first_number'],r['elapsed_ticks']),(24,23,22288))
        self.assertEqual(r['first_eight'],'missing acquisition evidence')
        self.assertEqual(r['extended'],'unverified LCD')
        self.assertEqual(r['after_clear'],2)

    def test_reject_changes_after_first_partial_lcd(self):
        for index,name,value in [(47,'video_number',0),(47,'asserted',False),(48,'epoch',2),
                                 (49,'keys',0),(49,'number',23),(50,'key',0),(-1,'ticks',1)]:
            with self.subTest(index=index,field=name):
                items=self.rows.copy()
                items[index]=dict(items[index],**{name:value})
                with self.assertRaises(ValueError):
                    explain(items)
        for end in (-1,-2):
            with self.assertRaises(ValueError):
                explain(self.rows[:end])
