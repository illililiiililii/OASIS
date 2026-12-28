import unittest
import zlib
from struct import pack
from oasis89_native_gcf import unpack,LIMIT
from check89_layout import av_order


def frame(raw,tail=b''):
    blob=zlib.compress(raw)+tail
    return b'RC\x08'+pack('<IHH',len(blob)+4,1,1)+blob


class Controls(unittest.TestCase):
    def test_reject_oversize_corrupt_or_joined_streams(self):
        sample=frame(b'BMdata')
        self.assertEqual(unpack(sample),b'RC\x01'+pack('<IHH',10,1,1)+b'BMdata')
        for data in (frame(b'BM'+bytes(LIMIT)),frame(b'BMx',zlib.compress(b'y')),
                     frame(b'XX'),sample[:-1],b'RC\x01'+sample[3:]):
            with self.subTest(size=len(data)),self.assertRaises(ValueError):
                unpack(data)

    def test_only_the_loader_proven_order(self):
        self.assertEqual(av_order('hot'),())
        first=av_order('front')
        self.assertEqual(first,[178,177,674])
        observed=av_order('boot')
        self.assertEqual(observed[:3],first)
        self.assertEqual(len(set(observed)),len(observed))
        self.assertEqual(len(observed),76)
        with self.assertRaises(ValueError):av_order('arbitrary')
