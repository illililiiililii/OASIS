"""Offline regression against the saved PC calibration failure screen."""
from array import array
from pathlib import Path
import sys
import unittest

from PIL import Image
from gd13my_display import LcdDisplay


class CalibrationStall(unittest.TestCase):
    def test_recorded_target_is_hidden_by_the_visited_set(self):
        png = (Path(__file__).resolve().parents[1] / 'docs/research/gd13my-hardware-acceleration/'
               'terra-fast-viewer/main-idlefix-cached-2.png')
        with Image.open(png) as source:
            image = source.convert('RGB')
            self.assertEqual(image.size, (800, 480))
            pixels = array('H', ((r >> 3) << 11 | (g >> 2) << 5 | (b >> 3)
                                 for r, g, b in image.getdata()))
        if sys.byteorder != 'little':
            pixels.byteswap()
        display = LcdDisplay()
        display._last_scanout = ((0, 800, 480, 1600, 0), pixels.tobytes(), None, None, None, ())
        self.assertEqual(display.calibration_contact(set()), (160, 96))
        self.assertIsNone(display.calibration_contact({(400, 240), (160, 96)}))


if __name__ == '__main__':
    unittest.main()
