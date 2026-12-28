"""Boundary cases for the .061 backup selector and per-copy proof."""
from unittest import TestCase
import struct
from check89_manager import pair,chain_quality,MANAGER,BACKUP,RES,FAT


class Manager(TestCase):
    def test_name_identity(self):
        for file,name,alias in ((MANAGER,'uComH_New.exe',b'UCOMH_NEEXE'),
                                (BACKUP,'UComH_new.up\0',b'UCOMH_~1UP ')):
            p=bytearray(512)
            p[0],p[11]=65,15
            label=name.encode('utf-16le')
            p[1:11],p[14:26],p[28:32]=label[:10],label[10:22],label[22:]
            p[32:43]=alias
            for x in alias:p[13]=((128 if p[13]&1 else 0)+p[13]//2+x)%256
            self.assertEqual(pair(p,32,file),p[32:64])
            for j in [0,1,11,13,26,30,32,40]:
                broken=p.copy()
                broken[j]^=1
                with self.assertRaises(ValueError):pair(broken,32,file)
            with self.assertRaises(ValueError):pair(p,32,MANAGER if file==BACKUP else BACKUP)

    def test_both_pages_and_copies(self):
        words={}
        for base in (RES,RES+FAT):
            words[base]=bytes(508)+struct.pack('<I',128)
            words[base+1]=struct.pack('<I',0xfffffff)+bytes(508)
        self.assertEqual(chain_quality(words.get,[127,128]),[2,2])
        words[RES+1]=bytes(512)
        self.assertEqual(chain_quality(words.get,[127,128]),[1,2])
        words[RES+FAT]=bytes(512)
        self.assertEqual(chain_quality(words.get,[127,128]),[1,1])
