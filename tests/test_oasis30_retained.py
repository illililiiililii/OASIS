"""No global allow-list for unexpected files or for unbound APPs."""
from unittest import TestCase
from unittest.mock import Mock, patch
import audit_gd13my_oem_app as audit
import gd13my_release_preflight as release


class Retained(TestCase):
    def test_named_pair_only(self):
        expected = {str(i): b'x' for i in range(122)}
        names = dict(expected, **{audit.RETAINED_RB:'RB'})
        fs = Mock()
        audit.retained_member(('other', 'pair'), expected, names, fs)
        fs.getsize.assert_not_called()
        self.assertEqual(len(expected), 122)
        for pair in (audit.A002_PAIR, audit.A003_PAIR):
            with self.assertRaises(ValueError):
                audit.retained_member(pair, expected, names | {'extra': 'bad'}, fs)
            with self.assertRaises(ValueError):
                audit.retained_member(pair, expected, expected, fs)
            fs.getsize.return_value = 78216449
            fs.readbytes.return_value = b'wrong data'
            with self.assertRaisesRegex(ValueError, 'content'):
                audit.retained_member(pair, expected, names, fs)
            self.assertNotIn(audit.RETAINED_RB, expected)

    def test_unbound_fails(self):
        for pair in (audit.A002_PAIR, audit.A003_PAIR):
            record = dict(archive=dict(zip(release.ARCHIVE_NAMES, pair)), failures=[])
            with patch.object(release, '_check_payloads', return_value=record):
                root = Mock()
                root.__truediv__ = Mock(return_value=Mock())
                self.assertIn('bound installed DiskA', release.check(root, None)['failures'][0])
