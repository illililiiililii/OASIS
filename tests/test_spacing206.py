"""Only consecutive zero frames on both channels inside the stream are gaps."""
import struct
import unittest
from check206_spacing import locate


class Gap(unittest.TestCase):
    def setUp(self):
        self.wave=[(100,9,44100,4096),(200,9,44100,4096)]
        self.ledger=[(i*10,'rx',ch,0x8004,0) for ch,n in ((6,12),(3,30)) for i in range(n)]
        self.prompts=[(i*10,i) for i in range(12)]
        self.raw=bytearray(8192)

    def read(self):
        return locate(self.raw,self.wave,self.ledger,self.prompts)

    def test_boundaries(self):
        for index in (2,6,1025,1031):
            struct.pack_into('<hh',self.raw,index*4,index%2,1-index%2)
        result=self.read()
        self.assertEqual(result['first_nonzero'],2)
        a,b=result['interior_over_four_frames']
        self.assertEqual((a['start'],a['frames'],a['buffer_tick'],a['guide_ack']),(7,1018,100,11))
        self.assertEqual((b['start'],b['frames'],b['buffer_tick'],b['guide_ack']),(1026,5,200,12))
        self.assertEqual(result['total_gap_frames'],1023)

    def test_one_channel(self):
        for value in ((0,22),(-1,0)):
            self.raw=struct.pack('<hh',*value)*2048
            self.assertEqual(self.read()['interior_over_four_frames'],[])

    def test_reject_missing_or_unordered(self):
        with self.assertRaises(AssertionError):self.read()
        self.raw[12]=1
        self.wave.reverse()
        with self.assertRaises(AssertionError):self.read()
        self.wave.reverse()
        self.ledger.pop()
        with self.assertRaises(AssertionError):self.read()
