import unittest
from check89_progress import bracket


class Bounds(unittest.TestCase):
    def setUp(self):
        self.seq=[dict(usb_read10_commands=n,guest_ticks=i*10*32768,at=50+20*i,
                       block_clock='native') for i,n in enumerate([0,4,6,8,10])]

    def test_uncertainty(self):
        result=bracket(self.seq,4,9)
        self.assertEqual(result,dict(first=[0,4],last=[8,10],delta=5,wall_ms=[40000,80000],
                                     ticks=[20*32768,40*32768],guest_per_mille=[250,1000]))

    def test_reject(self):
        for k,v in [('at',63),('at',100),('block_clock','unknown'),
                    ('guest_ticks',0),('usb_read10_commands',2)]:
            samples=[r.copy() for r in self.seq]
            samples[2][k]=v
            with self.assertRaises(ValueError):bracket(samples,4,9)
        for a,b in [(4,4),(4,12),(4,5),(3,4),(9,10)]:
            with self.assertRaises(ValueError):bracket(self.seq,a,b)
