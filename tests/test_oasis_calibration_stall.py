"""Offline regression against the saved PC calibration failure screen."""
from array import array
from pathlib import Path
from queue import SimpleQueue
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from PIL import Image
from gd13my_display import LcdDisplay
from view_gd13my import WindowedRun


class CalibrationStall(unittest.TestCase):
    def test_same_visible_target_is_not_retried_after_queue_is_drained(self):
        # Exercise the production enqueue path without assuming that the guest
        # actually accepted or rejected the 35 synthetic input samples.
        target = (160, 96)
        display = Mock()
        display.capture_rgb.return_value = ({'uniform': False}, b'unchanged')
        display.calibration_contact.side_effect = lambda visited: (
            None if target in visited else target)
        run = SimpleNamespace(
            observe_lcd_blit=lambda now: None, lcd_blit_active=False,
            display=display, cpu=SimpleNamespace(mem_read=Mock()), contains_ram=Mock(),
            lcd_stats={'boot': {'polls': 0, 'capture_seconds': 0}},
            navigation_ready=False, frame_poll_interval=0.1,
            auto_calibrate=True, uart=SimpleNamespace(output=b'Run Touch_Calib.EXE'),
            calibration_points=set(), pointer=SimpleQueue(), last_frame=b'unchanged')
        WindowedRun.publish_frame(run)
        self.assertEqual(run.calibration_points, {target})
        samples = [run.pointer.get_nowait() for _ in range(35)]
        self.assertEqual(samples, [(*target, True)] * 34 + [(*target, False)])
        self.assertTrue(run.pointer.empty())
        WindowedRun.publish_frame(run)
        self.assertTrue(run.pointer.empty())
        self.assertTrue(run.auto_calibrate)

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
