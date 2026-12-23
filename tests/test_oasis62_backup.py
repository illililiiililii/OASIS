import unittest
import zlib

from oasis62_backup import preview


def record(options, version=1, reserved=0):
    head = b'OASISGD13'+bytes((version,24,*options,reserved,0))
    return head + zlib.crc32(head).to_bytes(4,'little')


class Backup62(unittest.TestCase):
    def test_legacy_is_not_reset(self):
        self.assertEqual(len(preview(record([1,0,0,1,0,0,0]))),4)

    def test_sound_profiles(self):
        for mode in range(3):
            for level in (20,40,60,80):
                for privacy in (0,1):
                    self.assertEqual(len(preview(record([0,1,1,0,mode,level,privacy]))),7)

    def test_footer_version(self):
        for index,name in enumerate(('마이 메뉴','지도 음량'),1):
            self.assertIn(name,preview(record([1,0,1,1,0,40,0],2,index))[-1])
        for p in (record([1,0,0,1,0,0,0],2,1),record([1,0,1,1,0,40,0],2,3)):
            with self.assertRaises(ValueError):
                preview(p)

    def test_reject(self):
        p=[1,1,0,1,2,40,1]
        b=record(p)
        for bad in [b[:-1],b+b'!',record(p,version=2),record(p,reserved=1),
                    b[:11]+bytes([0])+b[12:],
                    record([1,0,1,1,0,0,1]),record([1,0,1,1,3,20,0]),
                    record([0,1,0,0,1,100,0]),record([1,0,2,1,1,40,0])]:
            with self.assertRaises(ValueError):
                preview(bad)
