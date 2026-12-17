"""Bound stock ROM call-chain checks without invoking a guest."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'tools/oasis_calibration_rom_trace.py'
ROM = Path('D:/gd13my-h264-neon/firmware/extracted/GD13MY/BSP/0002dfc7_kernel')


class CalibrationRomTrace(unittest.TestCase):
    def invoke(self, path):
        return subprocess.run([sys.executable, '-B', str(SCRIPT), str(path)],
                              cwd=ROOT, capture_output=True, text=True)

    def test_unpinned_input_is_rejected(self):
        with TemporaryDirectory() as directory:
            image = Path(directory) / 'other.bin'
            image.write_bytes(b'not a stock ROM')
            result = self.invoke(image)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('unexpected stock ROM', result.stderr)

    @unittest.skipUnless(ROM.is_file(), 'pinned stock ROM not present')
    def test_stock_call_and_dispatch(self):
        result = self.invoke(ROM)
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data['app_call'], '0x11628 -> 0x118d8 -> [0x12030]')
        self.assertEqual(data['export']['name'], 'TouchCalibrate')
        self.assertEqual(data['import_slot_value'], '0x40023968')
        self.assertEqual(data['coredll_dispatch'][3]['operands'], 'r3, [r3, #0x330]')


if __name__ == '__main__':
    unittest.main()
