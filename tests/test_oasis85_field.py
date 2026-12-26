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

    def collect(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as folder:
            if self.root.drive and self.root.drive.lower()==Path(folder).drive.lower():
                self.skipTest('two local drives required for this integration test')
            return m.collect(self.root,None,self.pins,Path(folder))

    def test_unused_never_archived(self):
        with self.assertRaisesRegex(ValueError,'unused'):
            self.collect()

    def test_marker_stop_after_copy(self):
        log=self.kit/'gate0_probe.log'
        raw=b'OASIS43 gate0_probe NEW\r\nBEGIN gate0_probe tick=7\r\nFAIL install.a_unknown tick=8\r\n'
        log.write_bytes(raw)
        report=self.collect()
        self.assertEqual(report['status'],'STOP')
        self.assertEqual(log.read_bytes(),raw)

    def test_edited_between_reads(self):
        from test_oasis61_field import example
        log=self.kit/'gate0_probe.log'
        log.write_bytes(example())
        original=m.verify
        def change(*args,**kw):
            result=original(*args,**kw)
            log.write_bytes(example()+b'\r\n')
            return result
        with patch.object(m,'verify',side_effect=change),self.assertRaises(ValueError):
            self.collect()

    def test_completed_report_never_approves(self):
        from test_oasis61_field import example
        (self.kit/'gate0_probe.log').write_bytes(example())
        self.assertEqual(self.collect()['installation'],'HOLD')

    def test_both_reserves_required(self):
        from oasis85_review import reserves
        for name in ('DiskA','DiskA3'):
            for key in ('available','free'):
                v={d:dict(available=m,free=m) for d,m in [('DiskA',32<<20),('DiskA3',8<<20)]}
                report=dict(status='OK',volumes=v,flags=[],installation='HOLD')
                self.assertEqual(reserves(report)['flags'],[])
                v[name][key]-=1
                self.assertEqual(reserves(report)['flags'],[name+'_preinstall_reserve'])
                self.assertEqual(report['installation'],'HOLD')

    def test_missing_license(self):
        (self.kit/'BEARSSL.txt').unlink()
        with self.assertRaises(ValueError):
            self.verify()
