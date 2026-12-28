"""Reject transient chain and content writes, even if data is put back."""
from io import BytesIO
from unittest import TestCase
from oasis27_trace import HEADER
from check89_retained import written, RES, FAT, ROOT, TARGET


class Guard(TestCase):
    def run_blocks(self, sectors):
        chunks = [HEADER.pack(i+1, 2048+s, len(raw)//512)+raw for i,(s,raw) in enumerate(sectors)]
        return written(BytesIO(b''.join(chunks)),2048,2048+524287,
                       {2: TARGET, 256: 'b'}, {0: bytes(512), 2: bytes(512)})

    def test_unrelated_entries_share_a_sector(self):
        out = self.run_blocks([(RES+2, bytes(4)+bytes([1])*508), (ROOT+1, bytes(256*2))])
        self.assertEqual(out['fat_link_hits'], 0)
        self.assertEqual(out['payload_hits'], 0)

    def test_either_fat_and_same_payload(self):
        for i in range(2):
            offset = RES+i*FAT
            out = self.run_blocks([(offset, bytes(8)+bytes([0x81])*504), (offset, bytes(512)),
                                   (ROOT+253, bytes(1024))])
            self.assertEqual(out['fat_link_hits'], 1)
            self.assertTrue(out['rb_link'])
            self.assertEqual(out['payload_hits'], 1)

    def test_escape(self):
        for start in (-1, 524287):
            with self.assertRaises(AssertionError):
                self.run_blocks([(start, bytes(1024))])
