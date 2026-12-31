"""Never publish unrelated data or treat a snapshot as an installation verdict."""
import json
from unittest import TestCase
from unittest.mock import patch
import check_a011_hold_snapshot as snap


class Snapshot(TestCase):
    def test_missing_or_overwritten_inputs(self):
        record=json.loads(snap.document('hold-subset',snap.BASE))
        files,receipts=snap.prepare()
        snap.bind(files,receipts,record)
        for change in (dict(files,extra=b'not allowed'),dict(files,**{next(iter(files)):b'changed'})):
            with self.assertRaises(ValueError):snap.bind(change,receipts,record)
        with self.assertRaises(ValueError):snap.bind(files,receipts[::-1],record)
        with self.assertRaises(ValueError):snap.bind(files,receipts,dict(record,release=True))
        with self.assertRaises(ValueError):snap.document('hold-subset','0'*64)

    def test_snapshot_never_uses_installer_roles(self):
        with patch.object(snap,'write_new') as write:
            for mode in ('stage','--install','--release','--usb'):
                with self.assertRaises(ValueError):snap.run(mode)
            write.assert_not_called()
        for path in snap.specs({'HOLD.md':b'a'}):
            self.assertEqual(path.split('/'),[snap.NAMES[8],'R13-HOLD','HOLD.md'])
