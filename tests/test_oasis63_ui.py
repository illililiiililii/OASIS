"""No OEM bytes. Only verify the enhanced Other-list container contract."""
import sys
from pathlib import Path
from struct import pack_into, unpack_from
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from oasis63_ui import other_scene


class OtherScene(unittest.TestCase):
    def setUp(self):
        self.data = b = bytearray(12500)
        self.pos = p = 4096
        pack_into('<4H2I', b, 12, 44, 92, 1884, 0, p, 12000)
        pack_into('<2sHI', b, p, b'ST', 31, 6911)
        b[p+87:p+115] = 'IDC_SHOT_NMN09'.encode('utf-16-le')
        pack_into('<B11x4hI', b, p+8+6265, 8, 658, 155, 129, 53, 31)
        for offset, item in ((0, 32), (213, 33)):
            pack_into('<I', b, p+8+6415+offset+20, item)

    def test_keep_native_rows_and_subsequent_shots(self):
        before = bytes(self.data)
        after, sectors = other_scene(self.data)
        p = self.pos
        self.assertEqual(before, self.data)
        self.assertEqual(unpack_from('<HI', after, p+2), (30, 6761))
        self.assertEqual(after[p+8+6265:p+8+6761], before[p+8+6415:p+8+6911])
        self.assertEqual(after[p+8+6761:], before[p+8+6761:])
        self.assertEqual(after[p+8:p+8+6265], before[p+8:p+8+6265])
        self.assertTrue(all(i//512 in sectors for i, (x,y) in enumerate(zip(before,after)) if x!=y))

    def test_unknown_item_or_header_rejected(self):
        for i in (2, 4, 87, 8+6265+20, 8+6415+20, 8+6415+213+20):
            data = self.data.copy()
            data[self.pos+i] ^= 1
            with self.assertRaises(ValueError):
                other_scene(data)


class NativeVolumeCapture(unittest.TestCase):
    def test_home_opens_stock_map_volume(self):
        from PIL import Image
        from hashlib import sha256
        directory = (Path(__file__).resolve().parents[1] / 'docs' / 'research'
                     / 'gd13my-hardware-acceleration' / 'oasis62' / 'integrated')
        # Compare only the OEM controls. The map clock and view can differ.
        for name in ('map-volume.png', 'volume.png', '../../oasis64/volume.png',
                     '../../oasis64/restored.png'):
            with self.subTest(name=name), Image.open(directory / name) as lcd:
                self.assertEqual(lcd.size, (800, 480))
                controls = lcd.crop((8, 65, 154, 390)).convert('RGB').tobytes()
                self.assertEqual(sha256(controls).hexdigest(),
                                 'c1a080b6b7ec69709fe030d8a14b8bb8d7b67521d3765d73fc571f850cb62c43')
