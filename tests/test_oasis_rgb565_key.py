import os
import random
import unittest
from pathlib import Path
from oasis_rgb565_key import KeyBlender

DLL = Path(os.environ.get('OASIS_RGB565_DLL', 'build/oasis-research/oasis-rgb565-key.dll'))


def reference(front, fs, back, bs, width, height, key):
    result = bytearray()
    key_bytes = key.to_bytes(2, 'little')
    for y in range(height):
        for x in range(width):
            f = front[y * fs + 2 * x:y * fs + 2 * x + 2]
            b = back[y * bs + 2 * x:y * bs + 2 * x + 2]
            result.extend(b if f == key_bytes else f)
    return bytes(result)


@unittest.skipUnless(DLL.is_file(), 'experimental DLL not built')
class NativeKeyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.blend = KeyBlender(DLL.resolve()).blend

    def test_different_strides_alignment_and_key_patterns(self):
        rng = random.Random(527)
        for w, h, fp, bp in ((1, 1, 0, 0), (3, 4, 2, 6), (37, 13, 3, 7), (800, 4, 1600, 4)):
            fs, bs = w * 2 + fp, w * 2 + bp
            front = bytearray(rng.randbytes((h - 1) * fs + w * 2))
            back = bytearray(rng.randbytes((h - 1) * bs + w * 2))
            for key in (0, 0xffff, 0x12a5):
                for y in range(h):
                    for x in range(w):
                        if (x + y) % 3 == 0:
                            front[y * fs + x * 2:y * fs + x * 2 + 2] = key.to_bytes(2, 'little')
                original = bytes(front), bytes(back)
                got = self.blend(front, fs, bytes(back), bs, w, h, key)
                self.assertEqual(got, reference(front, fs, back, bs, w, h, key))
                self.assertEqual((bytes(front), bytes(back)), original)

    def test_rejects_invalid_or_short_inputs(self):
        for args in ((b'\0', 2, b'\0\0', 2, 1, 1, 0),
                     (b'\0\0', 1, b'\0\0', 2, 1, 1, 0),
                     (b'\0\0', 2, b'\0\0', 2, 0, 1, 0),
                     (b'\0\0', 2, b'\0\0', 2, 1, 1, 65536)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.blend(*args)
        with self.assertRaises(TypeError):
            self.blend(memoryview(b'\0\0'), 2, b'\0\0', 2, 1, 1, 0)


if __name__ == '__main__':
    unittest.main()
