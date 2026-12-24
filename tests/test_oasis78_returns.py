import unittest
from oasis_surface import Surface
from oasis78_returns import reconcile


def pic(g,s,t):
    return dict(generation=g,seq=s,input_pa=0x83600000,output_pa=0x8364b000,
                submit=t,reply=t+1,irq_ack=t+2,released=t+3,
                missing=0,outside=False,fenced=True,size=100,consumed=100,status=0)


class Returns(unittest.TestCase):
    def setUp(self):
        self.s=Surface()
        self.s.restart()
        self.s.seq=self.s.retired=2
        self.rows=[pic(1,1,1),pic(1,2,4)]

    def test_full(self):
        self.assertEqual(len(reconcile(self.s,self.rows)),2)
        self.s.restart()
        self.s.restart()  # abandoned before any decode
        self.rows.append(pic(3,1,7))
        self.s.seq=1
        self.s.retired=3
        self.assertEqual(reconcile(self.s,self.rows)[-1][:2],[3,1])

    def test_missing_or_late(self):
        for change in (dict(generation=0),dict(seq=3),dict(seq=1),dict(input_pa=1),
                       dict(output_pa=1),dict(submit=3),dict(irq_ack=8),dict(fenced=False),
                       dict(outside=True),dict(consumed=99),dict(status=1),dict(missing=1)):
            with self.subTest(change=change),self.assertRaises(ValueError):
                reconcile(self.s,[self.rows[0],dict(self.rows[1],**change)])
        with self.assertRaises(ValueError):reconcile(self.s,self.rows[:1])
        self.s.seq=3
        with self.assertRaises(ValueError):reconcile(self.s,self.rows)

    def test_retirement_cannot_be_reset(self):
        self.s.published=1
        with self.assertRaises(ValueError):self.s.restart()
        self.assertEqual(self.s.generation,1)
        self.s.published=None
        self.s.foot.bad=1
        with self.assertRaises(ValueError):self.s.restart()
        with self.assertRaises(ValueError):reconcile(self.s,self.rows)
