import unittest
from oasis77_retire import retire


class Retire77(unittest.TestCase):
    def setUp(self):
        self.a=dict(event='ack',output_pa=0x8364b000,epoch72=1,seq=1,submit=2,reply=3,
                    irq_ack=4,retired=6,ticks=7,fenced=True,missing=0)
        self.s=dict(event='stop-retired72',epoch=2,seq=1,submit=7,reply=8,irq=9,released_at=10,ticks=11)
        self.e=dict(event='end',released=True,sw=0,reason='authenticated local exit',
                    stop='guest_stopped',irq26=4,received=4,acknowledged=4,pictures=3,retired=3)

    def test_separate_epochs(self):
        out=retire([self.a,self.s,self.e])
        self.assertEqual((out['observed_output'],out['stop_only'],out['aggregate_only']),(1,1,1))

    def test_invalid(self):
        for idx,changes in [(0,dict(irq_ack=7)),(0,dict(fenced=False)),(0,dict(missing=1)),
                            (1,dict(epoch=1)),(1,dict(submit=5)),(2,dict(acknowledged=3)),
                            (2,dict(released=False)),(2,dict(reason='timeout'))]:
            items=[self.a,self.s,self.e]
            items[idx]=dict(items[idx],**changes)
            self.assertRaises(ValueError,retire,items)
        self.assertRaises(ValueError,retire,[self.a,self.e,self.s])
