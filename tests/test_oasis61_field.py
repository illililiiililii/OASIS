"""Local replay of archived virtual CE observations and deliberately invalid copies."""
import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
import zlib

from gates47_media import ROOT
from gates47_results import BASE
import oasis61_field as field


SAMPLE = BASE.parent.parent / 'oasis60'


def example():
    """Minimal generated fixture, independent of the developer's archived CE log."""
    rows = [
        'OASIS43 gate0_probe NEW', 'BEGIN gate0_probe tick=1','install.a_absent tick=1',
        'CLOCK tick=10 year=1601 month=1 day=1 hour=1 minute=0 second=0 ms=0 utc=implausible',
        'OS major=6 minor=0', 'CPU arch=5 count=1 type=3080',
        'MEM physical=207085568 available=189579264', 'RAMFS bytes=1003520 free=946176',
        'TIMER probe_quantum_ms=40 qpc_hz=32768', 'BEFORE_PROCESS_SNAPSHOT tick=12',
        'PROCESS explorer.exe pid=1', 'SNAPSHOT count=1 explorer_seen=1',
        r'REG Drivers\Active', r'NODE 63 Name=HCD1: Key=Drivers\BuiltIn\MUSBOTG\Hcd',
        r'NODE 62 Name=DSK2: Key=Drivers\USB\ClientDrivers\Mass_Storage_Class\6',
        r'NODE 61 Name=NDS0: Key=Drivers\BuiltIn\NDIS',
        r'REG Drivers\BuiltIn', 'NODE NDIS Dll=NDIS.Dll',
        'STORE DSK2: USBHDProfile type=1073742848',
        *(f'VOLUME \\{v}\\ DSK{i}: GD13MY block=512 free=1 total=4'
          for v,i in (('DiskA',1),('DiskA2',1),('DiskA3',1),('DiskB',2))),
        'BEFORE_APP_SCAN tick=15','APP_SUMMARY files=0 bytes=0',
        'CLOCK tick=1010 year=1601 month=1 day=1 hour=1 minute=0 second=1 ms=0 utc=implausible',
        'END PARTIAL tick=1015']
    return ('\r\n'.join(rows)+'\r\n').encode('ascii')


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = example()
        cls.pair = [(SAMPLE/name).read_bytes() for name in ('system.png','product.png')]

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.input = self.root/'source'
        self.input.mkdir()
        self.log = self.input/field.LOG
        self.log.write_bytes(self.original)
        self.copy = self.root/'copy'

    def cli(self, check_copy=False):
        args = [str(self.input)]
        if check_copy:
            args += ['--copy',str(self.copy)]
        with contextlib.redirect_stdout(io.StringIO()) as out:
            rc = field.main(args)
        self.assertNotIn(str(self.root), out.getvalue())
        result = json.loads(out.getvalue())
        self.assertEqual((result['installation'],result['remote_execution']), ('HOLD','HOLD'))
        self.assertEqual(result['short_in'], 'not_measured')
        return rc, result

    def screens(self):
        for name, data in zip(field.LCD, self.pair):
            (self.input/name).write_bytes(data)

    @unittest.skipUnless((ROOT/'probe3/4000.usb').is_file(), 'optional .061 CE log')
    def test_archived_061(self):
        self.log.write_bytes((ROOT/'probe3/4000.usb').read_bytes())
        rc, result = self.cli()
        self.assertEqual(rc, 2)
        self.assertEqual(result['status'],'PARTIAL')
        self.assertNotIn('sha256',result)
        self.assertFalse(result['copy_checked'])
        evidence = result['driver_evidence']
        self.assertEqual(evidence['active_matches'], ['ethman','musb_hcd','musbotg','ndis','ndisuio'])
        self.assertEqual(evidence['registered_dll_matches'], ['musbotg','ndis','ndisuio','ethman'])
        self.assertEqual(evidence['usb_storage_nodes'],1)
        self.assertTrue(evidence['usb_diskb_link'])
        self.assertIn('wifi_adapter', evidence['untested'])

    def test_stock_app_does_not_authorize(self):
        stock = json.loads(BASE.read_bytes())['stock_app']
        rows = []
        for path, info in stock.items():
            name = path.replace('/','\\')
            rows.append(f"APP \\DiskA{name} size={info['bytes']} sha256={info['sha256']}")
        rows.append(f"APP_SUMMARY files=119 bytes={sum(x['bytes'] for x in stock.values())}")
        data = self.original.replace(b'APP_SUMMARY files=0 bytes=0','\r\n'.join(rows).encode())
        self.log.write_bytes(data.replace(b'PARTIAL',b'OK').replace(b'1601',b'2026')
                             .replace(b'utc=implausible',b'utc=unverified'))
        rc, result = self.cli()
        self.assertEqual(rc, 0)
        self.assertTrue(result['stock']['match_119'])
        self.assertIn('hid_input', result['driver_evidence']['untested'])

    def test_matching_folder_and_lcd_totals(self):
        self.screens()
        shutil.copytree(self.input,self.copy)
        rc, result = self.cli(True)
        self.assertEqual(rc,2)
        self.assertTrue(result['copy_checked'])
        self.assertEqual(result['changed_pixels'], dict(header=0,map=0,panel=76068,shortcuts=0))
        self.assertEqual(self.log.read_bytes(),self.original)
        self.assertEqual(sorted(os.listdir(self.input)),sorted([field.LOG,*field.LCD]))

    def test_marker_has_priority(self):
        for marker in ('present','unknown'):
            data = b'\r\n'.join(self.original.splitlines()[:2])
            self.log.write_bytes(data+f'\r\nFAIL install.a_{marker} tick=5\r\n'.encode())
            with patch.object(field,'_names',side_effect=RuntimeError('unreachable')):
                rc, result = self.cli(True)
            self.assertEqual(rc,3)
            self.assertEqual(result['marker'],marker)

    def test_copy_is_distinct_and_exact(self):
        self.screens()
        shutil.copytree(self.input,self.copy)
        with self.assertRaises(ValueError):
            field.inspect(self.input,self.input)
        for name in (field.LOG, *field.LCD):
            path = self.copy/name
            data = path.read_bytes()
            path.write_bytes(data[:-1] + bytes([data[-1]^1]))
            self.assertEqual(self.cli(True)[0],1)
            path.write_bytes(data)

    def test_metadata_and_registration_are_not_activation(self):
        data = self.original.replace(b'HCD1:',b'OTHER1:').replace(b'NDIS.Dll',b'unknown.dll')
        data = data.replace(b'APP_SUMMARY',b'CREDENTIAL_NAME private_example.key\r\nAPP_SUMMARY')
        data = data.replace(b'NODE 63 ',b'NODE private_device ')
        self.log.write_bytes(data)
        _, result = self.cli()
        evidence = result['driver_evidence']
        self.assertNotIn('private_',json.dumps(result))
        self.assertNotIn('musb_hcd', evidence['active_matches'])
        self.assertIn('ndis',evidence['active_matches'])
        self.assertNotIn('ndis',evidence['registered_dll_matches'])
        self.assertIn('musb_hcd_not_observed',result['flags'])

    def test_disk_chain_and_partial_enumeration(self):
        for label in (b'USBHDProfile',b'DSK2: GD13MY',b'Mass_Storage_Class'):
            result = field.analyze(self.original.replace(label,b'missing'))
            self.assertFalse(result['driver_evidence']['usb_diskb_link'])
            self.assertIn('usb_diskb_link_unconfirmed',result['flags'])
        for issue in (b'REG_LIMIT',b'REG_ENUM_INCOMPLETE'):
            result = field.analyze(self.original.replace(b'NODE 63 ',issue+b'\r\nNODE 63 '))
            self.assertIn('driver_inventory_incomplete',result['flags'])

    def test_ambiguous_storage(self):
        for token,row in ((b'NODE 62 ', b'NODE 60 Name=DSK2: Key=Other'),
                          (b'STORE DSK2:', b'STORE DSK2: Other')):
            result = field.analyze(self.original.replace(token,row+b'\r\n'+token))
            self.assertFalse(result['driver_evidence']['usb_diskb_link'])

    def test_reject_ambiguous_driver_rows(self):
        for old, new in [(b'NODE 62 ',b'NODE 63 '),(b'HCD1:',b'HCD1: Name=OTHER'),
                         (field.ACTIVE.encode(),field.BUILTIN.encode()),
                         (field.ACTIVE.encode(),field.ACTIVE.encode()+b' unavailable')]:
            self.log.write_bytes(self.original.replace(old,new))
            self.assertEqual(self.cli()[0],1)

    def test_refuse_extra_trigger_or_missing_pair(self):
        for name in ('install.a','install.ini','update.exe','before.png','private_123'):
            path = self.input/name
            path.write_bytes(b'ignored')
            rc,result = self.cli()
            self.assertEqual(rc,1)
            self.assertNotIn('private_123',json.dumps(result))
            path.unlink()

    def test_invalid_lcd_rejected(self):
        self.screens()
        original = self.pair[0]
        tag = b'tEXtprivate_comment'
        metadata = (len(tag)-4).to_bytes(4,'big') + tag + zlib.crc32(tag).to_bytes(4,'big')
        def frame(payload):
            packet = b'IDAT' + payload
            return (original[:33] + len(payload).to_bytes(4,'big') + packet +
                    zlib.crc32(packet).to_bytes(4,'big') + original[-12:])
        raw = bytes(2401*480)
        for data in (original[:-1],original+b'abc',b'a'*2_000_001,original[:33]+metadata+original[33:],
                     original[:37]+b'X'+original[38:], frame(b'bad'),
                     frame(zlib.compress(raw)+b'extra'), frame(zlib.compress(raw+b'\0')),
                     frame(zlib.compress(b'\x05' + raw[1:])), frame(zlib.compress(raw[1:]))):
            (self.input/field.LCD[0]).write_bytes(data)
            self.assertEqual(self.cli()[0],1)

    def test_hardlink_and_oversize(self):
        self.log.write_bytes(b'a'*1_048_577)
        self.assertEqual(self.cli()[0],1)
        self.log.write_bytes(self.original)
        os.link(self.log,self.root/'alias')
        self.assertEqual(self.cli()[0],1)

    def test_unchanged_after_review(self):
        self.screens()
        def mutate(*_):
            self.log.write_bytes(self.original + b'changed')
            return {}
        with patch('oasis60_station.compare',side_effect=mutate):
            self.assertEqual(self.cli()[0],1)


if __name__=='__main__':
    unittest.main()
