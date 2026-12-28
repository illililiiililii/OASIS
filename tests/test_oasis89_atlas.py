from hashlib import sha256
import unittest,zlib
from oasis89_atlas import Atlas,HEADER,IMAGE,BLOCK,ABS,DELTA,KEEP,MAX,PROTECTED
from check89_artsize import xor


def load(data):
    return Atlas(data,sha256(data).hexdigest())


class LocalArtwork(unittest.TestCase):
    def setUp(self):
        self.src=b'x'*MAX*3
        self.dst=b'r'*MAX+b'x'*MAX+b'y'*MAX
        a=zlib.compress(self.dst[:MAX])
        b=zlib.compress(xor(self.src[-MAX:],self.dst[-MAX:]))
        self.head=HEADER.pack(b'AV89',1,3,len(a)+len(b))
        self.image=IMAGE.pack(3,1900,len(self.src),zlib.crc32(self.src),zlib.crc32(self.dst),0)
        self.table=BLOCK.pack(0,len(a),ABS)+BLOCK.pack(0,0,KEEP)+BLOCK.pack(len(a),len(b),DELTA)
        self.blob=self.head+self.image+self.table+a+b

    def test_transaction(self):
        pack=load(self.blob)
        self.assertEqual(pack.select(3,1900,self.src,xor),self.dst)
        for i in PROTECTED:self.assertIs(pack.select(i,0,self.src,xor),self.src)
        src=bytearray(self.src)
        for args in ((3,1901,src,xor),(3,1900,src[:-4],xor),
                     (3,1900,src,lambda a,b:b),(3,1900,src,lambda a,b:a[:-1])):
            with self.assertRaises(ValueError):pack.select(*args)
        self.assertEqual(src,self.src)

    def test_protected_indices_and_sizes(self):
        with self.assertRaises(ValueError):Atlas(self.blob,'changed')
        with self.assertRaises(ValueError):load(self.blob[:-1])
        for bad in [*PROTECTED,675]:
            img=IMAGE.pack(bad,*IMAGE.unpack(self.image)[1:])
            with self.assertRaises(ValueError):load(self.blob.replace(self.image,img))
        for slot in [(0,0,ABS),(1,0,KEEP),(0,1,KEEP),(0,32890,ABS),(0xffffffff,1,DELTA),(0,1,3)]:
            with self.assertRaises(ValueError):
                load(self.blob.replace(self.table,BLOCK.pack(*slot)+self.table[8:]))

    def test_late_failure_does_not_commit(self):
        pack=load(self.blob[:-1]+bytes([self.blob[-1]^1]))
        source=bytearray(self.src)
        with self.assertRaises((zlib.error,ValueError)):pack.select(3,1900,source,xor)
        self.assertEqual(self.src,source)
