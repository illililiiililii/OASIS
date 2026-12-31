"""Controls for gain and alignment of the isolated guide."""
import random
import struct
import unittest
from check207_onset import aligned,mono


class Alignment(unittest.TestCase):
    def setUp(self):
        rng=random.Random(207)
        self.wave=[rng.choice((-540,210,300,726)) for _ in range(9000)]

    def test_known_offset_and_gain(self):
        r=aligned([0]*256+self.wave,[0]*620+[x//3 for x in self.wave])
        self.assertEqual(r['frame_offset'],364)
        self.assertEqual(r['control'],1.)
        self.assertEqual([v['ratio'] for v in r['windows']],[.333333]*10)

    def test_ambiguous_or_changed_control(self):
        signal=[0]*200+[8,-8]*4500
        with self.assertRaisesRegex(ValueError,'ambiguous'):aligned(signal,signal)
        a=[0]*200+self.wave
        with self.assertRaisesRegex(ValueError,'ambiguous'):aligned(a,a[:6500]+[-x for x in a[6500:]])

    def test_silence_and_truncation(self):
        for b in ([0]*9200,[0]*200+self.wave[:4500]):
            with self.assertRaises(ValueError):aligned(self.wave,b)

    def test_channels_must_match(self):
        self.assertEqual(mono(struct.pack('<hh',-97,-97)),[-97])
        with self.assertRaises(ValueError):mono(struct.pack('<hh',1,2))
