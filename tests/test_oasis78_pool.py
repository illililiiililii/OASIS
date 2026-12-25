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

    def test_reentrant_isolation_is_terminal(self):
        for stage in ('first','unmap','last','ledger'):
            with self.subTest(stage=stage):
                pool=Pool()
                log=[]
                operations=[]
                def read():
                    if stage==('last' if operations else 'first'):
                        pool.block('lost ownership')
                    if not operations and stage=='ledger':
                        log.append((DSP,1))
                    return self.base if operations else self.after
                def invoke(*args):
                    operations.append(args)
                    log.append((DSP,0))
                    if stage=='unmap':
                        pool.block('late stop')
                    return 1
                self.assertFalse(pool.rollback(self.base,self.after,read,invoke,log,
                                               4096,False,0,0x55555555))
                self.assertEqual(pool.state,'isolated')
                self.assertEqual(len(operations),int(stage in ('last','unmap')))
                self.assertEqual(pool.removed,0)

    def test_unrepresentable_va_cannot_be_accepted(self):
        for va in (-4096,0xfffff000,1<<32):
            with self.subTest(va=va):
                p=Pool()
                p.api('VirtualAllocEx',(1,0,8192,0x2000),va)
                p.api('VirtualCopyEx',(1,va,0x42,0x836000,8192,0x604),1)
                p.api('VirtualSetAttributes',(va,8192,4,12),1)
                self.assertFalse(p.accept(1,va,0x83600000,8192))
                self.assertEqual(p.state,'isolated')

    def test_interrupted_unmap_cannot_return_idle(self):
        def fault(*_):
            raise RuntimeError('driver error')
        with self.assertRaisesRegex(RuntimeError,'driver error'):
            self.pool.rollback(self.base,self.after,lambda:self.after,fault,[],
                               4096,False,0,0x55555555)
        self.assertEqual(self.pool.state,'isolated')
        with self.assertRaises(RuntimeError):
            self.pool.start()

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

    def test_partial_neighbour_large_page(self):
        # Count matches a single 4K PTE but this is a 64K descriptor.
        for image in (self.base,self.after):
            pack_into('<I',image[0],4,0x22000401)
            pack_into('<I',image[1],1024,0x82000801)
        self.base=(*self.base[:2],(0,1)+(0,)*14)
        self.after=(*self.after[:2],(1,1)+(0,)*14)
        self.check()

    def test_complete_neighbour_large_page(self):
        from oasis78_pool import table_check
        root,leaf,_=self.base
        pack_into('<I',root,4,0x22000401)
        counts=(0,16)+(0,)*14
        for entry in (0x82000801,0x82001801):
            leaf[1024:1088]=entry.to_bytes(4,'little')*16
            if entry==0x82000801:
                table_check((root,leaf,counts),4096,True)
            else:
                with self.assertRaisesRegex(ValueError,'misaligned'):
                    table_check((root,leaf,counts),4096,True)

    def test_live_view_mutation(self):
        def read():
            # A provider exposing the same bytearray can mutate it in place.
            pack_into('<I',self.after[1],75*4,0x82000802)
            return self.after
        def unmap(*args):
            self.fail('unstable translation reached teardown')
        self.assertFalse(self.pool.rollback(self.base,self.after,read,unmap,
                                            [],4096,False,0,0x55555555))
        self.assertEqual(self.pool.state,'isolated')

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
