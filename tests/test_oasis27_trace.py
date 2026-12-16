"""Validate request boundaries without opening any media."""
from io import BytesIO
import unittest
from oasis27_trace import HEADER
from oasis27_analyze import records


class OrderedWrites(unittest.TestCase):
    def test_repeated_lba(self):
        stream=BytesIO(HEADER.pack(1,16,2)+b'a'*1024+HEADER.pack(2,17,1)+b'b'*512)
        self.assertEqual(list(records(stream)),[(1,16,b'a'*1024),(2,17,b'b'*512)])

    def test_reject_incomplete(self):
        for buf in (b'x', HEADER.pack(1,12,1)+b'x'*511, HEADER.pack(1,0,0),
                    HEADER.pack(1,12,65537), HEADER.pack(2,12,1)+b'x'*512,
                    (HEADER.pack(1,12,1)+b'x'*512)*2):
            with self.subTest(size=len(buf)), self.assertRaises(ValueError):
                list(records(BytesIO(buf)))
