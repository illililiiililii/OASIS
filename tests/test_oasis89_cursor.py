import unittest
from check89_cursor import position


class Cursor(unittest.TestCase):
    def test_row_stride_and_store_group(self):
        def trace(row,group):
            offset=group*64
            dst=row*3200+offset
            src=row*1600+offset
            return dict(pc=0xc08ea168,lr=0xc08ea13c,dst=0x84000000+dst,
                        registers=[0,0,25-group,0,0xd3a30000+dst,1600,0xd6580000+src,0,1600,480-row])
        for y,i in ((0,0),(0,24),(479,24),(107,13)):
            self.assertEqual(position(trace(y,i)),(1600*y+64*i,0xd3a30000,0xd6580000))
        before=trace(212,0)
        before['pc']=0xc08e9ef0
        with self.assertRaises(AssertionError):position(before)
        before['registers'][:2]=[before['registers'][6],1600]
        self.assertEqual(position(before)[0],212*1600)
        self.assertEqual(position(before|{'pc':0xc08ea130})[0],212*1600)
        row=trace(479,25)
        row['pc']=0xc08ea1dc
        self.assertEqual(position(row),(768000,0xd3a30000,0xd6580000))
        for k,v in [('dst',0x84000000),('lr',0)]:
            with self.assertRaises(AssertionError):position(row|{k:v})
        with self.assertRaises(ValueError):position(row|{'pc':0xc08ea16c})
        with self.assertRaises(AssertionError):position(trace(50,25))
