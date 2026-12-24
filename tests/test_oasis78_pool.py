from struct import pack_into
import unittest
from oasis78_pool import Pool, DSP, OUTPUT


class Rollback(unittest.TestCase):
    def setUp(self):
        self.base=(bytearray(16384),bytearray(16384),(0,)*16)
        self.after=(bytearray(16384),bytearray(16384),(1,)+(0,)*15)
        pack_into('<I',self.after[0],(DSP>>20)*4,0x22000001)
        pack_into('<I',self.after[1],75*4,OUTPUT|0x802)
        self.pool=Pool()

    def check(self,n=4096,current=None,final=None,result=1,expected=0):
        reads=iter([current or self.after,final or self.base])
        log=[]
        def invoke(pc,addr,size):
            self.assertEqual((pc,addr,size),(0x102561b8,DSP,4096))
            log.append((DSP,0))
            return result
        self.assertFalse(self.pool.rollback(self.base,self.after,lambda: next(reads),
                                            invoke,log,n,False,0,0x55555555))
        self.assertEqual(len(log),expected)
        self.assertEqual(self.pool.state,'isolated')
        with self.assertRaises(RuntimeError):self.pool.start()

    def test_shared_leaf(self):
        for image in (self.base,self.after):
            pack_into('<I',image[0],4,0x22000001)
        self.check()

    def test_pa_alias(self):
        for image in (self.base,self.after):
            pack_into('<I',image[0],4,0x22000401)
            pack_into('<I',image[1],1024,OUTPUT|0x802)
        self.base=(*self.base[:2],(0,1)+(0,)*14)
        self.after=(*self.after[:2],(1,1)+(0,)*14)
        self.check()

    def test_overlong(self):self.check(n=4095)
    def test_changed_after_snapshot(self):self.check(current=self.base)
    def test_false_return(self):self.check(result=0,expected=1)
    def test_still_mapped(self):self.check(final=self.after,expected=1)

    def test_missing_teardown(self):
        self.pool.start()
        with self.assertRaises(RuntimeError):self.pool.start()
        self.assertFalse(self.pool.release(1))
        self.assertFalse(self.pool.release(1))

    def test_no_attributes(self):
        self.pool.api('VirtualAllocEx',(1,0,4096,0x2000),0x31000000)
        self.assertFalse(self.pool.accept(1,0x31000000,0x83600000,4096))
        with self.assertRaises(RuntimeError):self.pool.start()
