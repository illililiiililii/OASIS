"""Memory only. Never opens a block device."""
import unittest
from struct import pack_into
from unittest.mock import patch

from oasis87_fat import report
from oasis87_media import disk


def fixture():
    start,total=2048,15_000_000
    unit=dict(offset=start*512,length=total*512,size=(start+total)*512)
    raw=bytearray(4096)
    pack_into('<HBHBHHBH',raw,11,512,64,32,2,0,0,248,0)
    pack_into('<IIIHHIHH',raw,28,start,total,2000,0,0,2,1,6)
    raw[510:512]=b'\x55\xaa'
    raw[512:516]=b'RRaA'
    raw[996:1000]=b'rrAa'
    raw[1022:1024]=b'\x55\xaa'
    raw[3072:]=raw[:1024]
    return unit,raw


class Audit(unittest.TestCase):
    def test_volume(self):
        desc,raw=fixture()
        s=report(desc,raw)
        self.assertEqual(s['hidden'],2048)
        self.assertEqual(s['clusters'],(15_000_000-4032)//64)
        raw[1000:1008]=b'\xff'*8
        self.assertEqual(report(desc,raw),s)

    def test_both_headers_bad(self):
        for off,value,fmt in ((11,4096,'H'),(13,1,'B'),(14,4,'H'),(16,1,'B'),
                              (28,63,'I'),(32,1200,'I'),(36,1,'I'),(40,128,'H'),
                              (44,1,'I'),(48,5,'H'),(50,0,'H'),(510,0,'H')):
            unit,b=fixture()
            for row in (0,3072):
                pack_into('<'+fmt,b,row+off,value)
            with self.subTest(off=off),self.assertRaises(ValueError):
                report(unit,b)

    def test_mismatch(self):
        for pos in (300,512,996,1023,3072,3584,4068,4095):
            unit,b=fixture()
            b[pos]^=1
            with self.assertRaises(ValueError):
                report(unit,b)
        with self.assertRaises(ValueError):
            report(unit,b[:-1])

    @patch('oasis87_media.inspect_volume')
    @patch('oasis87_media.inventory')
    def test_identity_checked_first_and_after(self,inv,read):
        inv.side_effect=ValueError()
        with self.assertRaises(ValueError):
            disk('R')
        read.assert_not_called()
        inv.side_effect=[dict(serial='one'),dict(serial='two')]
        with self.assertRaises(ValueError):
            disk('R')
        read.assert_called_once_with(dict(serial='one'))
