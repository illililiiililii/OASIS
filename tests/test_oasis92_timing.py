import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from oasis92_timing import COLUMNS,timing
from oasis92_verify import digest,verify

HEADER = ','.join(COLUMNS)+'\n'
ROW = 'stock,map,1,30000,1001,10,15,16,17,17,25,28,29,2,1,PASS\n'


class Timing(unittest.TestCase):
    def test_delay(self):
        after = ROW.replace('stock','restored').replace(',17,25',',20,25')
        out = timing((HEADER+after+ROW).encode())
        self.assertAlmostEqual(out['records'][0]['full_delta_ms'],100.1)
        self.assertIn('slower_than_stock',out['flags'])
        self.assertIn('visibility_or_warning_review',out['flags'])
        self.assertFalse(out['overlay_23223_verified'])

    def test_mismatched_baseline(self):
        for change in (('map','cold'),('1001','1000'),('map,1','map,2')):
            after = ROW.replace('stock','enhanced').replace(*change)
            out = timing((HEADER+ROW+after).encode())
            self.assertIn('no_matching_baseline',out['flags'])
            self.assertNotIn('full_delta_ms',out['records'][1])

    def test_identical_full_time_can_hide_missing_early_safety_content(self):
        before = ROW.replace('16,17,17','15,15,17')
        after = ROW.replace('stock','restored').replace('28,29,2','29,31,3')
        out = timing((HEADER+before+after).encode())
        event = out['records'][1]
        for k in ('warning','guides','release','touch','black'):
            self.assertIn('regression_'+k,out['flags'])
        self.assertNotIn('regression_partial',out['flags'])
        self.assertEqual(event['black_delta_frames'],1)
        self.assertEqual(event['full_delta_ms'],0.0)
        self.assertAlmostEqual(event['guides_delta_ms'],2002/30)
        from oasis92_visit import brief
        text = brief(dict(inputs={'rear':out},edition='a011-r15-enhanced',issues=out['flags']))
        self.assertIn('경고 +33.4',text)
        self.assertIn('터치 +66.7',text)
        self.assertIn('보류',text)

    def test_malformed(self):
        for row in ('', ROW+ROW, ROW.replace('1001','0'), ROW.replace('stock,map','restored,aa'),
                    ROW.replace('15,16','28,16'), ROW.replace('2,1,PASS','7,2,PASS')):
            with self.assertRaises(ValueError):
                timing((HEADER+row).encode())

    def test_integrity(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            p = root/'evidence'
            p.write_bytes(b'trial')
            index = root/'SHA256.json'
            index.write_text(json.dumps([dict(path=p.name,bytes=5,sha256=digest(p))]))
            pin = digest(index)
            self.assertEqual(verify(root,pin),(1,5))
            p.write_bytes(b'error')
            with self.assertRaises(ValueError):
                verify(root,pin)
            p.write_bytes(b'trial')
            (root/'extra').write_bytes(b'')
            with self.assertRaises(ValueError):
                verify(root,pin)
            with self.assertRaises(ValueError):
                verify(root,'0'*64)
