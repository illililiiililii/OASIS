"""Tiny synthetic packs for offline consent ordering. No private assets required."""
from hashlib import sha256
import unittest
import zlib

from oasis89_atlas import Atlas, IMAGE, ABS, DELTA
from oasis101_pack import HEADER, BLOCK, KEEP, MAX, REF, optimize, uncompress, verify


def pin(data):
    return sha256(data).hexdigest()


def example(diff=3):
    directory = b''.join(IMAGE.pack(i,4*i,4,0,0,i) for i in range(3))

    def image(tag,value,op):
        a,b = (zlib.compress(bytes([v])*4) for v in (1,value))
        return (HEADER.pack(tag,3,3,len(a+b))+directory+
                BLOCK.pack(0,len(a),ABS)+BLOCK.pack(len(a),len(b),op)+
                BLOCK.pack(0,0,KEEP)+a+b)

    base = image(b'AV89',2,DELTA)
    return Atlas(base,pin(base)),image(b'AV99',diff,REF+DELTA)


class Pack101(unittest.TestCase):
    def test_one_stream(self):
        data = zlib.compress(bytes(MAX))
        self.assertEqual(uncompress(data),bytes(MAX))
        for bad in (b'',b'wrong',data[:-1],data+b'x',data+data,
                    zlib.compress(b''),zlib.compress(bytes(MAX+1))):
            with self.assertRaises(ValueError):
                uncompress(bad)

    def test_direct(self):
        base,data = example()
        ordered,direct = optimize(base,data,pin(data),[177,1,1,2],zlib.compress)
        self.assertEqual(ordered,(data,1))
        pack,n = direct
        self.assertEqual(n,0)
        rows = verify(pack,pin(pack),base)
        self.assertEqual(rows[1][::2],(0,DELTA))
        self.assertEqual(rows[2],(0,0,KEEP))
        self.assertEqual(uncompress(pack[base.start:base.start+rows[1][1]]),b'\x02'*4)
        self.assertEqual(optimize(base,data,pin(data),[177,2],zlib.compress),(ordered,ordered))

    def test_wrong_delta_or_encoder(self):
        base,data = example(4)
        with self.assertRaisesRegex(ValueError,'reconstructed'):
            optimize(base,data,pin(data),[1],zlib.compress)
        base,data = example()
        with self.assertRaisesRegex(ValueError,'recompression'):
            optimize(base,data,pin(data),[1],lambda _:zlib.compress(b'fail'))
        with self.assertRaisesRegex(ValueError,'unverified'):
            optimize(base,data,pin(base.data),[],zlib.compress)


if __name__=='__main__':
    unittest.main()
