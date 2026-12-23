"""Recorded PC CE frames, not a new run. Visibility is not touch proof."""
from pathlib import Path
import unittest

from PIL import Image


ROOT=Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis63'


def region(name,rect):
    with Image.open(ROOT/(name+'.png')) as frame:
        if frame.size!=(800,480):
            raise ValueError('wrong display mode')
        return frame.convert('RGB').crop(rect).tobytes()


class ObservedLCD(unittest.TestCase):
    def test_popup_and_icon_are_separate(self):
        entry=(104,7,180,61)
        volume=(8,65,154,390)
        full='after-settings'
        before='after-volume-u'
        child='after-volume-y'
        self.assertEqual(region(full,entry),region(child,entry))
        self.assertNotEqual(region(full,entry),region(before,entry))
        self.assertEqual(region(full,volume),region(child,volume))
        self.assertEqual(region(full,volume),region(before,volume))

    def test_parked_action_is_not_a_map_refresh(self):
        # The same map with different top-right action states.
        self.assertEqual(region('gps-home',(0,60,400,394)),region('parked',(0,60,400,394)))
        self.assertNotEqual(region('gps-home',(536,7,784,55)),region('parked',(536,7,784,55)))

    def test_simulated_speed_did_not_change_the_glyph(self):
        rect=(39,144,74,188)
        self.assertEqual(region('home',rect),region('gps-home',rect))
