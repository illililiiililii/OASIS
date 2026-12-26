from hashlib import sha256
from pathlib import Path
import os
import tempfile
import unittest
from unittest.mock import patch

import oasis85_field as m


class Medium(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.kit=self.root/'OASIS43'
        self.kit.mkdir()
        self.meta=self.root/m.SVI
        self.meta.mkdir()
        if os.name=='nt':
            import ctypes
            if not ctypes.windll.kernel32.SetFileAttributesW(str(self.meta),6):
                self.fail('could not create hidden test directory')
        self.pins={}
        for key,data in [('WPSettings.dat', bytes([12])+bytes(11)),
                         ('IndexerVolumeGuid','{01234567-1234-1234-1234-123456789abc}'.encode('utf-16le'))]:
            (self.meta/key).write_bytes(data)
            self.pins[key]=sha256(data).hexdigest()
        expected={}
        for name in ['BEARSSL.txt','gate0_probe.log','gate0_probe.exe']:
            data = name.encode()
            (self.kit/name).write_bytes(data)
            expected['oasis43/'+name.lower()]=sha256(data).hexdigest()
        checked=patch.object(m.field,'check',return_value={'files':expected})
        checked.start()
        self.addCleanup(checked.stop)

    def verify(self):
        return m.verify(self.root,None,self.pins)

    def test_legitimate(self):
        self.assertEqual(self.verify()['installation'],'HOLD')

    def test_trigger_anywhere(self):
        for parent in [self.root,self.meta,self.kit]:
            with self.subTest(parent=parent.name):
                p=parent/'install.a'
                p.write_bytes(b'')
                with self.assertRaises(ValueError):
                    self.verify()
                p.unlink()

    def test_modified_ticket(self):
        (self.kit/'gate0_probe.log').write_bytes(b'USED')
        with self.assertRaises(ValueError):
            self.verify()

    def test_metadata_replaced(self):
        (self.meta/'WPSettings.dat').write_bytes(bytes([12])+b'X'*11)
        with self.assertRaises(ValueError):
            self.verify()

    def test_missing_license(self):
        (self.kit/'BEARSSL.txt').unlink()
        with self.assertRaises(ValueError):
            self.verify()
