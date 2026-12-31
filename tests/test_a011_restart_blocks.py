"""Driver writes and exact stereo boundaries, without emulating CE."""
import unittest
from check_a011_restart_blocks import blocks


class RestartBlocks(unittest.TestCase):
    def setUp(self):
        self.rows=[(t,9,44100,4096) for t in (5,10,12,17)]
        # Last nonzero left sample at 1021 and first right sample at 3073.
        self.pcm=bytearray(16384)
        self.pcm[1021*4]=1
        self.pcm[3073*4+2]=1

    def test_partial_blocks_and_stereo(self):
        self.assertEqual(blocks(self.rows,self.pcm,1022,3073,11),([-1,1],3,6))
        for left,right in ((1021,3073),(1022,3074),(1023,3073),(1022,3072)):
            with self.assertRaises(ValueError):
                blocks(self.rows,self.pcm,left,right,11)

    def test_new_signal_unordered_or_incomplete_writes_fail(self):
        for rows in (self.rows[:-1],self.rows[::-1]):
            with self.assertRaises(AssertionError):
                blocks(rows,self.pcm,1022,3073,11)
        self.pcm[2048*4+3]=1
        with self.assertRaises(ValueError):
            blocks(self.rows,self.pcm,1022,3073,11)
