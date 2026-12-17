"""Offline, disposable DiskA and actual 516-byte journal records. No viewer."""
from datetime import datetime, timezone
from hashlib import sha256
import os
from pathlib import Path
from struct import pack, pack_into
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from pyfatfs.PyFat import PyFat
from pyfatfs.PyFatFS import PyFatFS

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import audit_gd13my_oem_app as oem
import gd13my_release_preflight as preflight


class BoundTest(unittest.TestCase):
    def test_small_diska_fixture_is_not_canonical(self):
        # The production size gate must still reject the synthetic geometry.
        with self.assertRaisesRegex(ValueError, 'Unexpected DiskA size'):
            oem.verify_diska_metadata(bytes(40 * 1024 * 1024))

    def test_handoff(self):
        av = '/Application/Av/RBMedia_lit.gcf'
        entries = [(av, b'A')]
        # This 40 MiB synthetic FAT exercises snapshot binding, not the
        # separate canonical 256 MiB DiskA metadata gate. Keep production
        # validation intact and scope the substitute to this fixture alone.
        with TemporaryDirectory() as tmp, patch.object(oem, 'app_files', return_value=entries), \
                patch.object(preflight, 'app_files', return_value=entries), \
                patch.object(oem, 'verify_diska_metadata'):
            root = Path(tmp)
            raw, media, disk = root/'raw', root/'media', root/'disk'
            raw.touch()
            size = 40 * 1024 * 1024
            fat = PyFat()
            fat.mkfs(str(raw), PyFat.FAT_TYPE_FAT32, size=size)
            fat.close()
            with PyFatFS(str(raw)) as fs:
                fs.makedirs('/Application/Av')
                fs.writebytes(av, b'A')
            mbr = bytearray(512)
            mbr[510:] = b'\x55\xaa'
            mbr[450] = 0x0c
            pack_into('<II', mbr, 454, 1, size//512)
            disk.write_bytes(mbr + raw.read_bytes())
            with media.open('wb') as source:
                source.write(mbr)
                source.truncate(512 + size)
            archives = [root/name for name in oem.ARCHIVE_NAMES]
            for a in archives:
                a.write_bytes(b'abc')
            journals = [root/'j1', root/'j2']
            # Record changes to unused sector in the reserved range. j2 masks j1.
            for j in journals:
                j.write_bytes(pack('<I', oem.DISK_START_LBA + 5) + bytes(512))
            args = media, disk, root, journals
            pin = oem.audit(*args, check_av=True)['binding_sha256']
            with self.assertRaisesRegex(ValueError, 'pinned'):
                oem.bound_snapshot(*args, None)
            frozen = oem.bound_snapshot(*args, pin)
            self.assertIsInstance(frozen.volume, bytes)
            self.assertIsInstance(frozen.payloads[0], bytes)
            self.assertEqual(frozen.volume, raw.read_bytes())
            for path, offset in [(media, 0), (disk, 0), (disk, 512*5), (journals[0], 4),
                                 (archives[0], 0), (archives[1], 0)]:
                with self.subTest(path=path, offset=offset):
                    stat = path.stat()
                    with path.open('r+b') as f:
                        f.seek(offset)
                        original = f.read(1)
                        f.seek(offset)
                        f.write(b'Z')
                    os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns))
                    with self.assertRaisesRegex(ValueError, 'binding changed'):
                        oem.bound_snapshot(*args, pin)
                    with path.open('r+b') as f:
                        f.seek(offset)
                        f.write(original)

            original_reader = oem.read_update_journal

            def change_during_read(path, parts):
                records = original_reader(path, parts)
                if path == journals[0]:
                    stat = path.stat()
                    with path.open('r+b') as f:
                        f.seek(4)
                        f.write(b'Z')
                    os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns))
                return records

            with patch.object(oem, 'read_update_journal', side_effect=change_during_read):
                with self.assertRaisesRegex(ValueError, 'journal changed after snapshot'):
                    oem.bound_snapshot(*args, pin)
            journals[0].write_bytes(journals[1].read_bytes())

            real_snapshot = oem.bound_snapshot

            def replace_after_check(*params):
                snapshot = real_snapshot(*params)
                archives[0].write_bytes(b'xyz')
                return snapshot
            now = datetime.now(timezone.utc)
            with patch.object(oem, 'bound_snapshot', side_effect=replace_after_check):
                result = preflight.check_bound(root, now, media, disk, journals, pin)
            self.assertEqual(result['binding_sha256'], pin)
            self.assertEqual(result['archive'][archives[0].name], sha256(b'abc').hexdigest())
            self.assertEqual(result['physical_installation'], 'HOLD')
            self.assertTrue(result['failures'])
            with self.assertRaisesRegex(ValueError, 'binding changed'):
                preflight.check_bound(root, now, media, disk, journals, pin)


if __name__ == '__main__':
    unittest.main()
