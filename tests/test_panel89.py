"""PC fixture input policy checks, separate from a CE success."""
from queue import SimpleQueue
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock
from check89_mediapanel import Panel,Station,STATION,historical,unconnected


class MediaPanel(TestCase):
    def trial(self):
        g=SimpleNamespace(controls=SimpleQueue(),stock_boot=True,events={'boot':1},
                          wait_for_navigation=False,record=Mock(),tap=Mock(),
                          closing=Mock(),micom=Mock())
        Panel.prep(g)
        g.full=unconnected()
        g.fm=historical('oasis88/enhanced-fm.png',STATION)
        g.home_visible=lambda pic:Panel.home_visible(g,pic)
        return g

    def test_native_start_needs_queue_and_navigation_ack(self):
        with self.assertRaises(AssertionError):
            Panel.prep(SimpleNamespace(controls=None,stock_boot=True))
        g=self.trial()
        self.assertTrue(g.wait_for_navigation)
        self.assertEqual(g.events,{'boot':1})
        self.assertIsNot(g.contacts89,g.events)

    def test_stale_or_empty_fm_card_never_opened(self):
        g=self.trial()
        empty=historical('oasis89/sound89-idle.png',
                         'd2a6b39fe54e19fd948934f97a1b71ff6acd54da9021cb4d19c6d4e6aabec6bb')
        for t,pic in [(0,g.home),(16000,empty),(16384,g.home),(30000,g.home)]:
            Station.observe(g,pic,t)
        g.tap.assert_not_called()
        Station.observe(g,g.home,32768)
        g.tap.assert_called_once_with(750,112)
        self.assertEqual(g.phase,'fm')
        Station.observe(g,g.home,65536)
        g.tap.assert_called_once_with(750,112)
        g.micom.request_display.assert_not_called()

    def test_full_station_required_before_navigation(self):
        g=self.trial()
        g.phase='fm'
        for t,pic in [(1,g.fm),(32768,g.fm),(32769,g.full),(32770,g.fm)]:
            Station.observe(g,pic,t)
        g.micom.request_display.assert_not_called()
        Station.observe(g,g.fm,65538)
        g.micom.request_display.assert_called_once_with('navigation')
        g.tap.assert_not_called()
        self.assertEqual(g.phase,'navi')
