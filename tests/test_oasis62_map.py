from hashlib import sha256
from pathlib import Path
import unittest

from PIL import Image
from oasis62_map import MAP_RGB, valid_transition
from oasis58_review import anomalies61, pictures61


class FullMap62(unittest.TestCase):
    def setUp(self):
        self.row=dict(event='map62-transition',proof=dict(
            digest=MAP_RGB,no_target=True,overlays=0,visible=False,
            parks=1,resumes=0,last_park=100,last_resume=-1,epoch=True),
            seq=1,submit=1,reply=2,irq_ack=3,retired=4,ticks=5,pictures=1)

    def test_independent_full_map(self):
        path=Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis62/map.png'
        with Image.open(path) as source:
            self.assertEqual(source.size,(800,480))
            rgb=bytearray(source.convert('RGB').tobytes())
        self.assertEqual(sha256(rgb).hexdigest(),MAP_RGB)
        self.assertTrue(valid_transition(self.row))
        rgb[0]^=1
        self.row['proof']['digest']=sha256(rgb).hexdigest()
        self.assertFalse(valid_transition(self.row))

    def test_deny(self):
        for key,bad in [('overlays',1),('visible',True),('epoch',False),('last_resume',200),
                        ('resumes',1),('parks',3),('no_target',False),('digest','')]:
            row=dict(self.row,proof=dict(self.row['proof'],**{key:bad}))
            self.assertFalse(valid_transition(row))
            self.assertIn('scanout',anomalies61([row,dict(event='end')]))
        self.assertFalse(valid_transition(dict(self.row,retired=6)))
        self.assertFalse(valid_transition(dict(self.row,proof={})))

    def test_stock_is_not_a_projection(self):
        rows=[dict(event='start58',decoder='dsp'),self.row,dict(event='end',pictures=1,retired=1)]
        result=pictures61(rows)
        self.assertEqual((result['visible'],result['transitions'],result['unknown']),(0,1,0))
        self.assertIn('no visible output',anomalies61(rows))
