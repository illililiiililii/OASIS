from unittest import TestCase
from check_a011_rejoin_gap import span,zeros


class Continuity(TestCase):
    active=b'\x00\x00\x01\x00'

    def test_stereo_and_edges(self):
        f=self.active
        self.assertEqual(zeros(f+bytes(8)+f,1),(1,3))
        self.assertEqual(zeros(f,0),(0,0))
        for data,i in ((f,1),(bytes(4)+f,0),(f+bytes(4),1),(f+b'x',0)):
            with self.assertRaises(ValueError):
                zeros(data,i)

    def test_dma_uncovered(self):
        pcm=self.active+bytes(16)+self.active
        bus=self.active+bytes(28)+self.active
        def calls(extra=3):
            return [(0,3,0,[1],[2]+[0]*16+[12]),(3,6,extra,[3],[4]+[0]*16+[12])]
        observed=span(calls(),pcm,bus,3)
        self.assertEqual(observed['uncovered_frames'],3)
        self.assertEqual(observed['boundary_delta'],0)
        self.assertEqual(span(calls(0),pcm,pcm,3)['uncovered'],[])
        with self.assertRaises(AssertionError):
            span(calls(),pcm,bus[:12]+self.active+bus[16:],3)
        with self.assertRaises(AssertionError):
            span(calls(-1),pcm,pcm,3)
