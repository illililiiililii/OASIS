from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import check_a011_pc_guide as guide


class Guide(TestCase):
    def setUp(self):
        a,b,r,d,t,g=guide.ROLES
        self.lists={name:dict(bytes=i+1) for i,name in enumerate((a,b,r+'/enhanced',r+'/base'))}
        self.receipt=dict(version=guide.R11,physical=False,release=False,installed=False,
                          independent=True,role=r,checked=dict(enhanced=dict(bytes=3),base=dict(bytes=4)))
        self.delivery=dict(version=guide.R11,physical=False,release=False,independent_payload_bytes=10,
                           existing_pc_kits=dict(present_unchecked=[r],absent=[a,b,g],checked={d:{},t:{}}))

    def test_conditional_estimate(self):
        self.assertEqual(guide.plan(self.lists,self.receipt,self.delivery),
                         dict(install_payload=3,restore_payload_historical=7,fresh_restore_reread_required=True))

    def test_r12_space_and_receipt_are_not_interchangeable(self):
        self.assertIn(guide.R12,guide.pinned(guide.GUIDE12).decode())
        self.assertEqual(guide.json.loads(guide.pinned('a011-r12-pc-restore.json'))['version'],guide.R12)
        with self.assertRaises(ValueError):
            guide.plan(self.lists,self.receipt,self.delivery,guide.R12)
        a,b=(d|dict(version=guide.R12) for d in (self.receipt,self.delivery))
        self.assertEqual(guide.plan(self.lists,a,b,guide.R12)['install_payload'],3)
        with self.assertRaises(ValueError):
            guide.plan(self.lists,a,b)
        with self.assertRaises(ValueError):
            guide.run('prepare','A011-R13')

    def test_virtual_evidence_is_one_profile_only(self):
        r=guide.json.loads(guide.pinned('a011-r12-restore.json'))
        self.assertEqual(guide.enhanced_space(r)['restore']['free_clusters'],189581)
        for change in (dict(profile='base'),dict(cycle=2),dict(physical=True),dict(floor_clusters=65535)):
            with self.assertRaises(ValueError):
                guide.enhanced_space(r|change)

    def test_virtual_margin_and_writes(self):
        for stage,key,wrong in [('install-applied','final_free',72243*512),
                                ('restore-applied','final_allowance_clusters',189581),
                                ('restore-applied','margin_above_floor_at_peak',0),
                                ('install-prepared','volume_free_at_peak',0),
                                ('restore-applied','release',{}),('install-cold','overlay_sectors',[1,0,0])]:
            r=guide.json.loads(guide.pinned('a011-r12-restore.json'))
            target=r['history'][stage]
            if key not in ('release','overlay_sectors'):target=target['space']
            target[key]=wrong
            with self.assertRaises(ValueError):
                guide.enhanced_space(r)

    def test_swapped_or_unproven(self):
        for change in (dict(version='A011-R10'),dict(independent=False),
                       dict(checked=dict(enhanced=dict(bytes=4),base=dict(bytes=3)))):
            with self.assertRaises(ValueError):
                guide.plan(self.lists,self.receipt|change,self.delivery)
        self.delivery['existing_pc_kits']['present_unchecked']=[]
        with self.assertRaises(ValueError):
            guide.plan(self.lists,self.receipt,self.delivery)

    @patch.object(guide,'reserve')
    def test_stale_insert_and_no_overwrite(self,reserve):
        with TemporaryDirectory() as tmp:
            dest=Path(tmp).resolve()/'draft'
            files={guide.GUIDE:b'hold','PAIRING.json':b'{}'}
            report=guide.assemble(dest,files)
            reserve.assert_called_once()
            self.assertEqual(report['files'],2)
            with self.assertRaises(FileExistsError):
                guide.assemble(dest,files)
            (dest/guide.GUIDE).write_bytes(b'pass')
            (dest/guide.CHECKSUMS).write_bytes(guide.manifest(files|{guide.GUIDE:b'pass'}))
            with self.assertRaises(ValueError):
                guide.verify(dest,files)

    def test_pinned_guide_and_receipt(self):
        self.assertIn(guide.R11,guide.pinned(guide.GUIDE).decode())
        self.assertEqual(guide.json.loads(guide.pinned('a011-r11-pc-restore.json'))['version'],guide.R11)
