"""A contended host preview must not disconnect a running phone."""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from view_gd13my import WindowedRun


class Snapshot(unittest.TestCase):
    def test_contended(self):
        with tempfile.TemporaryDirectory() as temp:
            stub = SimpleNamespace(output=Path(temp)/'bench', last_frame=b'abc', last_frame_size=(1,1),
                                   live_png=True, live_png_denied=0)
            frame = stub.output.with_suffix('.png')
            frame.write_bytes(b'old')
            with patch.object(Path,'write_bytes',side_effect=PermissionError('locked')):
                WindowedRun.save_lcd_snapshot(stub)
                self.assertEqual(stub.live_png_denied,1)
                self.assertEqual(frame.read_bytes(),b'old')
                stub.live_png=False
                with self.assertRaises(PermissionError):
                    WindowedRun.save_lcd_snapshot(stub)
            stub.live_png=True
            with patch.object(Path,'write_bytes',side_effect=OSError('storage full')):
                with self.assertRaises(OSError):
                    WindowedRun.save_lcd_snapshot(stub)
            WindowedRun.save_lcd_snapshot(stub)
            self.assertEqual(frame.read_bytes()[:8],b'\x89PNG\r\n\x1a\n')
