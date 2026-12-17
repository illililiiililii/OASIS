"""Offline RGB confirmation optimization checks; no input is injected."""
from hashlib import sha256
import random
import struct
import unittest
from unittest.mock import patch

import gd13my_display as module
from gd13my_display import LcdDisplay
from oasis_calibration_fast import calibration_contact


class FastCalibration(unittest.TestCase):
    def make_display(self, row_padding, keying):
        width, height = 800, 480
        stride = width * 2 + row_padding
        span = stride * (height - 1) + width * 2
        geometry = ((height - 1) << 16) | (width - 1)
        base, other, key = 0x100000, 0x400000, 0xf818
        front = bytearray(b'\xff' * span)
        back = bytearray(b'\xff' * span)
        rng = random.Random(8273 + row_padding + keying)
        for _ in range(1500):
            x, y = rng.randrange(570, 798), rng.randrange(18, 82)
            struct.pack_into('<H', front, y * stride + x * 2,
                             key if keying and x % 2 else rng.randrange(65536))
            struct.pack_into('<H', back, y * stride + x * 2, rng.randrange(65536))
        display = LcdDisplay()
        display.active = (base, 0, geometry, 0x0d, row_padding + 1, 1)
        if keying:
            display.video = (other, 0, geometry, 0x0d, row_padding + 1, 1)
            display.color_key = key
        planes = {base: front, other: back}
        display.capture_rgb(lambda address, size: planes[address][:size],
                            lambda address, size: address in planes and len(planes[address]) >= size)
        return display

    def test_exact_confirmation_and_negative_on_real_composed_frames(self):
        visited = set(module.CALIBRATION_POINTS)
        for padding in (0, 16):
            for keyed in (False, True):
                with self.subTest(padding=padding, keyed=keyed):
                    display = self.make_display(padding, keyed)
                    scanout = display._last_scanout
                    reference = sha256(b''.join(module.RGB565[display.scanout_pixel(scanout, x, y)]
                        for y in range(18, 82) for x in range(570, 798))).hexdigest()
                    with patch.object(module, 'CALIBRATION_CONFIRM', reference):
                        self.assertEqual(display.calibration_contact(visited), (400, 230))
                        self.assertEqual(calibration_contact(display, visited), (400, 230))
                    with patch.object(module, 'CALIBRATION_CONFIRM', '00' * 32):
                        self.assertEqual(calibration_contact(display, visited), display.calibration_contact(visited))
                    self.assertEqual(calibration_contact(display, set()), display.calibration_contact(set()))

    def test_uncaptured_state_falls_back(self):
        display = LcdDisplay()
        self.assertEqual(calibration_contact(display, set(module.CALIBRATION_POINTS)), None)

    def test_production_uses_composed_rows_and_falls_back_if_capture_missing(self):
        display = self.make_display(16, True)
        visited = set(module.CALIBRATION_POINTS)
        scanout = display._last_scanout
        reference = sha256(b''.join(module.RGB565[display.scanout_pixel(scanout, x, y)]
            for y in range(18, 82) for x in range(570, 798))).hexdigest()
        with patch.object(module, 'CALIBRATION_CONFIRM', reference):
            with patch.object(display, 'scanout_pixel', wraps=display.scanout_pixel) as pixel:
                self.assertEqual(display.calibration_contact(visited), (400, 230))
                self.assertEqual(pixel.call_count, 3)
            display._last_capture = None
            with patch.object(display, 'scanout_pixel', wraps=display.scanout_pixel) as pixel:
                self.assertEqual(display.calibration_contact(visited), (400, 230))
                self.assertEqual(pixel.call_count, 3 + 64 * 228)

    def test_reference_restores_capture_even_when_detection_raises(self):
        from oasis_calibration_reference import install_legacy_calibration
        class Display:
            _last_capture = object()
            def calibration_contact(self, visited):
                self.assert_uncached = self._last_capture is None
                raise RuntimeError('test')
        display = Display()
        saved = display._last_capture
        install_legacy_calibration(Display)
        with self.assertRaises(RuntimeError):
            display.calibration_contact(set())
        self.assertTrue(display.assert_uncached)
        self.assertIs(display._last_capture, saved)
