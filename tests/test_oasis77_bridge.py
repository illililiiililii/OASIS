"""Tests for offline translation evidence, independent of per-machine firmware."""
import unittest
from struct import pack_into
from oasis77_bridge import owned_prefix, DSP, OUTPUT


class Delta(unittest.TestCase):
    def setUp(self):
        self.base=(bytes(16384),bytes(16384),(0,)*16)
        self.r=bytearray(16384)
        self.l=bytearray(16384)
        pack_into('<I',self.r,(DSP>>20)*4,0x22000001)
        pack_into('<I',self.l,75*4,OUTPUT|0x802)

    def extent(self):
        return owned_prefix(self.base,(self.r,self.l,(1,)+(0,)*15),DSP,OUTPUT,770048)

    def test_empty_tail(self):
        self.assertEqual(self.extent(),4096)

    def test_foreign(self):
        self.r[-1]=1
        with self.assertRaises(ValueError):self.extent()

    def test_stale(self):
        self.base=(self.base[0],bytes(self.l),self.base[2])
        with self.assertRaises(ValueError):self.extent()

    def test_counter(self):
        self.base=(*self.base[:2],(1,)+(0,)*15)
        with self.assertRaises(ValueError):self.extent()

    def test_large(self):
        pack_into('<I',self.l,75*4,(OUTPUT&~65535)|0x801)
        with self.assertRaises(ValueError):self.extent()

    def test_hole(self):
        pack_into('<I',self.l,77*4,(OUTPUT+8192)|0x802)
        with self.assertRaises(ValueError):self.extent()
