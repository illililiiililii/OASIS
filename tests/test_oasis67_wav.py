from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
import struct
import wave
from oasis67_wav import prepare, preview


class Wav(TestCase):
    def setUp(self):
        d = TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.src = Path(d.name) / "src.wav"
        self.out = Path(d.name) / "out.wav"

    def write(self, data, channels=1, rate=48000):
        with wave.open(str(self.src), "wb") as f:
            f.setparams((channels, 2, rate, 0, "NONE", ""))
            f.writeframes(data)

    def test_levels_and_copy(self):
        self.write(struct.pack("<hh", -32768, 1024))
        for gain in (25, 50, 75, 100):
            p = prepare(self.src, gain)
            self.assertEqual(len(p), 115200)
            self.assertEqual(struct.unpack_from("<hh", p), (-60 * gain, -60 * gain))
            self.assertFalse(any(p[8:]))
        self.write(struct.pack("<hh", 100, -200), 2)
        self.assertEqual(struct.unpack_from("<hh", prepare(self.src, 100)), (100, -200))
        preview(self.src, self.out)
        with self.assertRaises(FileExistsError):
            preview(self.src, self.out)

    def test_reject(self):
        for data, c, hz in [
            (b"x", 1, 48000),
            (b"xx", 1, 44100),
            (bytes(20), 1, 48000),
            (b"ab" * 28801, 1, 48000),
            (b"ab" * 57602, 2, 48000),
            (b"ab" * 6, 3, 48000),
        ]:
            self.write(data, c, hz)
            with self.assertRaises(ValueError):
                prepare(self.src)
        self.write(b"ab" * 28800)
        original = self.src.read_bytes()
        for bad in [
            original[:-1],
            original + b"!",
            b"RIFF",
            original[:20] + b"xx" + original[22:],
        ]:
            self.src.write_bytes(bad)
            with self.assertRaises(ValueError):
                prepare(self.src)
