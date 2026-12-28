import unittest
from unittest.mock import patch
from types import SimpleNamespace
from threading import Event
from check89_display import Observed, Navi, PARK, classify, v, SITES


class Owner(unittest.TestCase):
    def test_separate_eligibility(self):
        for owner,current,key in [(0,1,'no-map'),(1,0,'vacant'),(1,1,'map'),(1,2,'other')]:
            self.assertEqual(classify('foreground',{5:owner,0:current}.get),key)
        read={0:62,4:0,7:63}.get
        self.assertEqual(classify('reply',read),63)
        self.assertEqual(classify('park_reply',read),62)
        self.assertEqual(classify('allowed',read),0)
        self.assertEqual(classify('projection',read),1)
        self.assertTrue(all((pc&4095)+len(bytes.fromhex(pin))<=4096 for pc,(_,pin) in SITES.items()))

    def test_unconfirmed_map_never_sends_second_key(self):
        g=object.__new__(Observed)
        g.closing=Event()
        g.first_park=None
        g.uart=SimpleNamespace(output=bytearray())
        g.phase='park'
        g.stop_reason=None
        with patch.object(Navi,'inspect_projection'):
            g.clock_ticks=lambda:900
            g.inspect_projection()
            self.assertIsNone(g.first_park)
            g.uart.output.extend(PARK)
            g.inspect_projection()
            self.assertEqual(g.first_park,900)
            g.clock_ticks=lambda:899+8*v.GUEST_TICKS_PER_SECOND
            g.inspect_projection()
            self.assertFalse(g.closing.is_set())
            g.clock_ticks=lambda:900+8*v.GUEST_TICKS_PER_SECOND
            g.inspect_projection()
        self.assertTrue(g.closing.is_set())
        self.assertTrue(g.stop_reason)
        self.assertEqual(g.phase,'park')


class UnconnectedReference(unittest.TestCase):
    def test_button_missing_is_independent_of_terrain_and_clock(self):
        from check89_navikey import distinct,reference,MAP,ENTRY,CLOCK,map_match
        stock=reference('base-map.png',MAP)
        current=stock.copy()
        current.paste((255,255,255),CLOCK)
        self.assertTrue(map_match(current,stock))
        current.paste((0,0,0),ENTRY)
        self.assertFalse(map_match(current,stock))
        delta=distinct(current,stock)
        self.assertTrue(delta['entry_changed'])
        self.assertEqual(delta['other_pixels'],0)
        current.putpixel((205,138),(255,0,128))
        self.assertEqual(distinct(current,stock)['other_pixels'],1)
        self.assertFalse(map_match(current,stock))

    def test_route_uses_all_unconnected_pixels_not_a_mask(self):
        from check89_display import unconnected
        from check89_navikey import DOC,map_match,reference,MAP,Image
        from check89_navikey import distinct
        base=reference('base-map.png',MAP)
        ctrl=unconnected()
        self.assertEqual(distinct(ctrl,base)['other_pixels'],57)
        self.assertFalse(map_match(ctrl,base))
        with Image.open(DOC/'oasis89'/'nav89-missing.png') as img:
            old=img.convert('RGB')
        self.assertFalse(map_match(old,ctrl))
        self.assertEqual(distinct(old,ctrl)['all_outside_clock'],(104,7,180,61))
        changed=ctrl.copy()
        changed.putpixel((109,68),base.getpixel((109,68)))
        self.assertFalse(map_match(changed,ctrl))
