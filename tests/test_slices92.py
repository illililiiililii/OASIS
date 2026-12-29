import unittest
from concurrent.futures import ThreadPoolExecutor
from check92_slices import Planar,Slice,encoded_packets


class Slices(unittest.TestCase):
    def test_same_owned_and_no_delayed_frame(self):
        payload=next(encoded_packets(7))
        reference=Planar()
        first=reference.frame(payload)
        reference.close()
        for n in (2,4):
            d=Slice(n)
            with ThreadPoolExecutor(1) as pool:
                for fn,args in ((d.frame,(payload,)),(d.close,())):
                    with self.assertRaises(RuntimeError):
                        pool.submit(fn,*args).result()
            self.assertEqual(d.frames,0)
            self.assertEqual(d.frame(payload),first)
            d.close()
            with self.assertRaises(RuntimeError):
                d.frame(payload)

    def test_no_partial_delivery_or_retry(self):
        picture=next(encoded_packets(7))
        for n in (2,4):
            for payload in (b'',b'bad',picture*2,b'\x00'*524289):
                d=Slice(n)
                with self.assertRaises(ValueError):
                    d.frame(payload)
                self.assertTrue(d.failed)
                self.assertEqual(d.frames,0)
                with self.assertRaises(RuntimeError):
                    d.frame(picture)
                with self.assertRaises(ValueError):
                    d.close()
                self.assertIsNone(d.codec)

    def test_no_frame_parallelism(self):
        for invalid in (-1,0,1,8):
            with self.assertRaises(ValueError):
                Slice(invalid)
