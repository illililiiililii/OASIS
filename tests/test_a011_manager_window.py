from hashlib import sha256
from struct import pack_into
from unittest import TestCase

from check_a011_manager_window import ROOT,RES,FAT,image,exposure,filename


class Manager(TestCase):
    def test_single_or_damaged_chain_cannot_confirm_manager(self):
        n=967
        disk=bytearray((ROOT+n)*512)
        slot=(2,n*512)
        tail=dict(manager_sha256=sha256(bytes(n*512)).hexdigest(),backup_sha256='old')
        self.assertEqual(image(disk,None,tail),'absent')
        self.assertEqual(image(disk,(0,0),tail),'empty')
        for base in (RES,RES+FAT):
            self.assertEqual(image(disk,slot,tail),'unconfirmed-chain')
            for k in range(2,n+2):
                pack_into('<I',disk,base*512+4*k,k+1 if k<n+1 else 0xfffffff)
        self.assertEqual(image(disk,slot,tail),'new')
        disk[-1]=1
        self.assertEqual(image(disk,slot,tail),'unconfirmed-bytes')
        pack_into('<I',disk,RES*512+4*22,99)
        self.assertEqual(image(disk,slot,tail),'unconfirmed-chain')

    def test_repeat_cannot_watch_overlapping_or_unverified_manager(self):
        from unittest.mock import patch
        import check_a011_manager_window as window
        previous=(242317,495104)
        with patch.object(window,'slot',return_value=previous),patch.object(window,'image',return_value='old'):
            for other in ((242316,496128),(243283,496128),(1,496128),(512000,496128),(323923,495104)):
                with self.assertRaisesRegex(ValueError,'overlapping'):
                    window.replay('install',None,None,{},None,[previous,other])
            with self.assertRaisesRegex(ValueError,'overlapping'):
                window.replay('install',None,None,{},None,[(1509,495104),(323923,496128)])

    def test_alias_checksum(self):
        entry=bytes.fromhex('41750043006f006d0048000f00275f004e00650077002e006500000078006500')
        self.assertEqual(filename(entry,b'UCOMH_NEEXE'),'ucomh_new.exe')
        with self.assertRaises(ValueError):filename(entry,b'UCOMH_NEUP ')

    def test_backup_is_not_an_independent_copy(self):
        def row(i,name,shared=False):
            return dict(first=i,last=i,exe=name,backup='old',dir_links=2,
                        same_entry_chain=shared,marker_size=1,marker_byte=1)
        rows=[row(1,'old',True),row(2,'absent'),row(3,'empty'),row(4,'new')]
        result=exposure(rows)
        self.assertFalse(result['independent_backup'])
        self.assertEqual((result['commands'],result['first_valid_replacement']),(2,4))
        for delta in (dict(backup='absent'),dict(marker_size=0),dict(marker_byte=0),
                      dict(dir_links=1),dict(first=1),dict(same_entry_chain=True)):
            with self.assertRaises(ValueError):exposure([rows[0],rows[1]|delta,*rows[2:]])
        with self.assertRaises(ValueError):exposure(rows[:-1])
