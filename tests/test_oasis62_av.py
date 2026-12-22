"""Read-only checks for enhanced AV62. Never boot CE or write a candidate."""
from hashlib import sha256
from pathlib import Path
from struct import unpack_from
import unittest
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import patch

import oasis62_av as av


def contrast(a, b):
    def luminance(rgb):
        r,g,b = (c / 255 for c in rgb)
        def linear(c):
            return c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4
        return .2126 * linear(r) + .7152 * linear(g) + .0722 * linear(b)
    low, high = sorted([luminance(a), luminance(b)])
    return (high+.05)/(low+.05)


class Guard(unittest.TestCase):
    def test_no_unreviewed_data(self):
        with self.assertRaises(ValueError):
            av.render(b'other')
        with self.assertRaises(ValueError):
            av.overlay(None, object())
        with patch.object(av,'SURFACE','bad'), self.assertRaises(ValueError):
            next(av.resources(None))

    def test_partial_tail_on_fragmented_chain(self):
        # Isolate the second COW pass in RAM. Never open an image or FAT driver.
        data = bytes(1030)
        replacement = bytes(512) + b'B'*512 + b'C'*6
        volume = BytesIO(b'P'*4096)
        for address, size in ((2048,1024),(0,6)):
            volume.seek(address)
            volume.write(bytes(size))
        chain = (8,3)
        info = SimpleNamespace(bytes_per_cluster=1024,
                               get_data_cluster_address={8:2048,3:0}.__getitem__)
        fs = SimpleNamespace(fs=info,readbytes=lambda _:data)
        with (patch.object(av.base,'overlay',return_value=chain),
              patch.object(av.base,'verify'),
              patch.object(av,'render',return_value=(replacement,{0,1,2})),
              patch.object(av,'DIGEST',sha256(replacement).hexdigest())):
            self.assertEqual(av.overlay(fs,volume),chain)
            self.assertEqual(volume.getvalue(),
                b'C'*6+b'P'*2042+bytes(512)+b'B'*512+b'P'*1024)
            # A stale sector cannot be overwritten.
            with self.assertRaises(ValueError):
                av.overlay(fs,volume)

    def test_readback(self):
        with patch.object(av.base, 'layout', return_value=(1,2)):
            with self.assertRaises(ValueError):
                av.verify(None,(2,1))


ARCHIVE = Path(__file__).resolve().parents[1]/'build/native-capsules-release/app/GD13MY'


@unittest.skipUnless(ARCHIVE.is_dir(), 'requires private reviewed AV58 archive')
class Pixels(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old = av.base.art()
        cls.new,cls.sectors = av.render(cls.old)

    def test_only_expected_pixels(self):
        self.assertEqual(sha256(self.new).hexdigest(),av.DIGEST)
        self.assertEqual(len(self.new),len(self.old))
        index, count, start, shots = av.base.index_layout(self.old)
        changed = set()
        cursor = 0
        for n in range(count):
            pos = index+20*n
            guid = self.old[pos:pos+16]
            offset = start+unpack_from('<I',self.old,pos+16)[0]
            begin,end,w,h,stride = av.base.bitmap_layout(self.old,offset)
            self.assertGreaterEqual(begin,cursor)
            self.assertEqual(self.old[cursor:begin],self.new[cursor:begin])
            cursor = end
            if self.old[begin:end]==self.new[begin:end]:
                continue
            changed.add(n)
            self.assertNotIn(n,av.base.AV_CAMERA_RESOURCES)
            self.assertFalse(any(guid in shots[i] for i in av.base.AV_PROTECTED_SHOTS))
            before = memoryview(self.old)[begin:end].cast('H')
            after = memoryview(self.new)[begin:end].cast('H')
            for y in range(h):
                row = y*stride
                self.assertEqual(before[row+w:row+stride],after[row+w:row+stride])
            self.assertFalse(any(a!=b and (a in av.KEYS or b in av.KEYS)
                                 for a,b in zip(before,after)),n)
        self.assertEqual(self.old[cursor:],self.new[cursor:])
        self.assertEqual(changed,{*av.TUNER,*av.FOOTERS,*av.BODIES,*av.STRIPS,170,497})
        actual = {i//512 for i in range(0,len(self.new),512)
                  if self.old[i:i+512]!=self.new[i:i+512]}
        self.assertTrue(actual <= self.sectors)
        self.assertEqual(len(actual),8437)

    def test_readout_and_footer(self):
        faces = [av.source_bitmap(self.new,n) for n in av.TUNER]
        for y in range(327):
            self.assertEqual(len({im.getpixel((x,y)) for im in faces for x in (0,im.width-1)}),1)
            self.assertGreaterEqual(contrast((222,227,236),faces[0].getpixel((100,y))),4.5)
        for n,w in av.STRIPS.items():
            strip = av.source_bitmap(self.new,n)
            self.assertEqual(strip.size,(4*w,61))
            colors = [strip.getpixel((i*w+20,30)) for i in range(4)]
            self.assertEqual(len(set(colors)),4)
            for i in (0,1,3):
                self.assertGreaterEqual(contrast((0,0,0),colors[i]),4.5)

    def test_popup_owner_and_mute(self):
        before,after = [av.source_bitmap(g,170) for g in (self.old,self.new)]
        self.assertEqual(after.size,(895,69))
        for a,b in zip(before.get_flattened_data(),after.get_flattened_data()):
            if a[0]>=65:
                self.assertEqual(a,b)
        message = av.source_bitmap(self.new,497)
        for y in range(10,62):
            self.assertGreaterEqual(contrast((222,227,236),message.getpixel((300,y))),4.5)


if __name__=='__main__':
    unittest.main()
