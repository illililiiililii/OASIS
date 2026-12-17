from pathlib import Path
import tempfile
import unittest

from oasis_exfat_hotpath import extract

ROM = Path('D:/gd13my-h264-neon/firmware/extracted/GD13MY/BSP/0002dfc7_kernel')


class ExfatHotpath(unittest.TestCase):
    def test_unrecognized_rom_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'not-stock.bin'
            path.write_bytes(b'not a stock kernel')
            with self.assertRaisesRegex(ValueError, 'hash'):
                extract(path)

    @unittest.skipUnless(ROM.is_file(), 'Requires the read-only pinned ROM')
    def test_pinned_branch_and_import_targets(self):
        data = extract(ROM)
        cache = {row['pc']: row for row in data['regions']['cache_lookup']}
        self.assertEqual(cache['0xc02ce4a4']['operands'], 'r0, #0x7d0')
        self.assertEqual(cache['0xc02ce4a8']['operands'], '#0xc02d40fc')
        self.assertEqual(cache['0xc02ce4ac']['operands'], '#0xc02ce498')
        self.assertEqual(next(row['symbol'] for row in data['imports'] if row['stub'] == '0xc02d40fc'),
                         'coredll.dll!Sleep')
        self.assertEqual(next(row['symbol'] for row in data['imports'] if row['stub'] == '0xc02d3edc'),
                         'fsdmgr.dll!FSDMGR_ReadDisk')
