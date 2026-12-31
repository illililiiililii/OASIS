from unittest import TestCase
from unittest.mock import patch
import check_a011_hold_bundle as bundle


class HoldOnly(TestCase):
    def test_fixed_paths_and_modes(self):
        with patch.object(bundle,'base_files') as source:
            for invalid in ('--install','--usb','--approve','--release','--stage',''):
                with self.assertRaises(ValueError):bundle.run(invalid)
            source.assert_not_called()
        self.assertEqual(bundle.ARCHIVE.parent,bundle.DEST.parent)
        self.assertIn('PC-HOLD',bundle.ARCHIVE.name)
        self.assertEqual(bundle.SIDECAR.name,bundle.ARCHIVE.name+'.sha256')

    def test_only_fixed_metadata(self):
        info=bundle.build_info()
        self.assertEqual(info['version'],'A011-R13')
        self.assertEqual(info['verdict'],'HOLD')
        self.assertEqual(info['restore_for'],'enhanced')
        self.assertEqual(info['components']['enhanced']['rollback_files'],12)
        self.assertEqual(info['components']['base']['rollback_files'],6)
        for k in ('physical_dsp','usb_written','release','installation_approved','pc_ready','field_ready'):
            self.assertIs(info[k],False)
        with self.assertRaises(ValueError):bundle.assemble({},info)
        with self.assertRaises(ValueError):
            bundle.assemble({str(i):bundle.described(b'x') for i in range(195)},info)

    def test_reserve_includes_allocation_margin(self):
        with patch.object(bundle,'reserve') as check:
            bundle.capacity(bundle.DEST,1800000)
            check.assert_called_once_with(bundle.DEST,1800000+bundle.HEADROOM)
