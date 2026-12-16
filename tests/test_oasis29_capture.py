"""OASIS capture protocol negative controls on a small private fixture."""
import unittest
from unittest.mock import patch
import oasis29_capture as cap


class TestCapture(unittest.TestCase):
    def setUp(self):
        original = bytes(3072*512)+b'A'*512+b'B'*512
        self.size=patch.object(cap,'SIZE',len(original))
        self.size.start()
        self.addCleanup(self.size.stop)
        self.one=cap.Capture(original,cap.digest(original))
        self.two=cap.Capture(original,cap.digest(original))

    def test_receipt(self):
        a, buf=self.one.prepare(3072,b'X'*512)
        b, same=self.two.prepare(3072,b'Y'*512)
        self.assertEqual(same,buf)
        with self.assertRaises(ValueError):
            self.one.checkpoint()
        with self.assertRaises(ValueError):
            self.one.prepare(3073,b'B'*512)
        for ticket, packet in [(b,same),(a,buf[:-1]),(a,bytearray(buf)),(a,b'')]:
            with self.assertRaises(ValueError):
                self.one.release(ticket,packet)
        self.assertEqual(self.one.release(a,buf),(3072,b'X'*512))
        c, new=self.one.prepare(3072,b'Z'*1024)
        self.assertEqual(new,cap.KEY.pack(3073)+b'B'*512)
        self.one.release(c,new)
        self.assertEqual(self.one.checkpoint(),buf+new)
        d, empty=self.one.prepare(3073,b'Z'*512)
        self.assertEqual(empty,b'')
        with self.assertRaises(ValueError):
            self.one.release(c,empty)
        self.one.release(d,empty)
        self.assertEqual(self.one.checkpoint(),buf+new)

    def test_protected(self):
        for k,b in [(3071,bytes(1024)),(3073,bytes(1024)),(3072,b''),(3072,bytes(511)),
                    (3072,bytearray(512)),(3072.0,bytes(512))]:
            with self.assertRaises(ValueError):
                self.one.prepare(k,b)
        self.assertEqual(self.one.checkpoint(),b'')
