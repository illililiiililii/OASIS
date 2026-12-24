import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import oasis77_field as field
from test_oasis61_field import example


class Field77(unittest.TestCase):
    def test_stop(self):
        log=b'OASIS43 gate0_probe NEW\r\nBEGIN gate0_probe tick=7\r\nFAIL install.a_unknown tick=8\r\n'
        self.assertEqual('STOP',field.budget(field.evidence.analyze(log))['status'])

    def test_zero_headroom_and_missing_inventory(self):
        result=field.budget(field.evidence.analyze(example()))
        self.assertIn('below_virtual_install_peak_delta',result['flags'])
        self.assertIn('app_inventory_review',result['flags'])
        self.assertEqual(result['installation'],'HOLD')

    def test_space_is_no_grant(self):
        r=field.evidence.analyze(example())
        r['volumes']['DiskA'].update(total=262144000,available=1667072,free=1667072)
        self.assertEqual(field.budget(r)['space']['headroom_vs_virtual_delta'],0)
        self.assertEqual(r['installation'],'HOLD')

    def test_distinct_usb_roles(self):
        src=example().replace(b'NODE 61 ',b'NODE 45 Name=UFN1: Key=Drivers\\BuiltIn\\PDCI\r\nNODE 61 ')
        src=src.replace(b'NODE NDIS ',b'NODE PDCI Dll=ISP1582Function.dll Prefix=UFN\r\nNODE NDIS ')
        ev=field.evidence.analyze(src)['driver_evidence']
        self.assertEqual(ev['pdci_active_nodes'],1)
        self.assertTrue(ev['isp1582_registered'])
        self.assertEqual(ev['physical_connector'],'unverified')
        other=src.replace(b'PDCI\r',b'MUSBOTG\r')
        self.assertEqual(field.evidence.analyze(other)['driver_evidence']['pdci_active_nodes'],0)

    def test_missing_or_unexpected_platform(self):
        src=example().replace(b'OS major=6',b'OS major=5').replace(b'arch=5',b'arch=0')
        result=field.budget(field.evidence.analyze(src))
        self.assertTrue({'unexpected_os','screen_unconfirmed','volume_report_incomplete',
                         'arm_unconfirmed'}<=set(result['flags']))
        self.assertEqual(result['assessment'],'review_flags')
        self.assertEqual(result['installation'],'HOLD')

    def test_sw(self):
        with TemporaryDirectory() as tmp:
            a,b=[Path(tmp)/name for name in ('A','B')]
            for folder in (a,b):
                folder.mkdir()
                (folder/'sw_decode_bench.log').write_bytes(b'partial')
            with self.assertRaises(ValueError):field.review_sw(a,b)
            with self.assertRaises(ValueError):field.review_sw(a,a)
            with patch('gates46_results.parse',return_value={'header':{'gops':1,'mask':15}}):
                self.assertTrue(field.review_sw(a,b)['copy_checked'])
                (b/'sw_decode_bench.log').write_bytes(b'changed')
                with self.assertRaises(ValueError):field.review_sw(a,b)

    def test_extra(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'install.a').touch()
            for label in field.KITS:
                with self.assertRaises(ValueError):
                    field.check(root,label)

    def test_reviewed_packages(self):
        if not all(p.exists() for p,_ in field.KITS.values()):
            self.skipTest('PC-only archives unavailable')
        with TemporaryDirectory() as tmp, patch.object(field,'TARGET',Path(tmp)/'kit'):
            field.stage()
            for name in field.KITS:
                media=field.TARGET/name/'USB'
                with self.assertRaises(ValueError):
                    field.check(media,'Gate0' if name=='SW' else 'SW')
                log,=media.rglob('*.log')
                log.write_bytes(b'used')
                with self.assertRaises(ValueError):
                    field.check(media,name)
