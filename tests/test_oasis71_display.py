"""Separate CPU copy, scanout and actual visibility without accepting partial proof."""
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

from oasis_live_phone import screen, sha


class Display71(unittest.TestCase):
    def test_scanout(self):
        raw = b'x' * 768000
        rgb = b'y' * 1152000
        info = dict(width=800, height=480, uyvy_planes=1)
        guest = NS(
            display=NS(uyvy=[None, 1], capture_rgb=lambda *_: (info, rgb)),
            cpu=NS(mem_read=lambda *_: raw), contains_ram=None,
            reference_display=NS(convert_uyvy=lambda *_: rendered),
        )
        layout = (1, 0, 0, 800, 480, 800, 480, 1600, len(raw))
        with patch('oasis_live_phone.uyvy_layout', side_effect=lambda regs, *_: layout if regs else None):
            for arrived in (True, False):
                for scanned in (True, False):
                    rendered = rgb if scanned else bytes(len(rgb))
                    pic = dict(packed_sha256=sha(raw) if arrived else sha(b'old'))
                    obs = screen(guest, pic)
                    self.assertEqual(obs['vid'], 2)
                    self.assertEqual(obs['dsp_matches_plane'], arrived)
                    self.assertEqual(obs['plane_matches_lcd'], scanned)
                    self.assertEqual(obs['visible'], arrived and scanned)
            info['uyvy_planes'] = 2
            obs = screen(guest, pic)
            self.assertFalse(obs['visible'])
            self.assertNotIn('plane_matches_lcd', obs)
