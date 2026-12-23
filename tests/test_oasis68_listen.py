"""Synthetic edge fixtures are data validation only, not listening samples."""

import unittest
import wave
from pathlib import Path
from struct import pack, unpack_from
from tempfile import TemporaryDirectory

from oasis68_listen import NAMES, PEAK, RATE, pcm, render


class Listen(unittest.TestCase):
    def sample(self, p, n, value):
        with wave.open(str(p), "wb") as f:
            f.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
            f.writeframes(pack("<hh", value, -32768) + bytes((n - 2) * 2))

    def test_reject(self):
        with TemporaryDirectory() as temp:
            p = Path(temp) / "test.wav"
            for n in (RATE * 3 - 1, RATE * 4 + 1):
                self.sample(p, n, 1)
                with self.assertRaises(ValueError):
                    pcm(p)

    def test_pack(self):
        with TemporaryDirectory() as temp:
            src = Path(temp)
            for i, name in enumerate(NAMES):
                self.sample(src / (name + ".wav"), RATE * 3, 100 * i)
            dst = src / "preview"
            render(src, dst)
            with wave.open(str(dst / "listen.wav"), "rb") as f:
                self.assertEqual(f.getnframes(), 36 * RATE + 11 * RATE // 2)
                self.assertEqual(unpack_from("<hh", f.readframes(2), 4), (-PEAK, -PEAK))
            with self.assertRaises(FileExistsError):
                render(src, dst)
            self.sample(src / (NAMES[1] + ".wav"), RATE * 3, 0)
            with self.assertRaisesRegex(ValueError, "duplicate"):
                render(src, src / "duplicates")
