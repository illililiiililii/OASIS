"""Local PC input bridge tests, no image, firmware execution or real USB."""
from pathlib import Path
from queue import Empty, SimpleQueue
from tempfile import TemporaryDirectory
from threading import Event
from types import SimpleNamespace
import unittest


class HomeIdle(unittest.TestCase):
    def setUp(self):
        from oasis54_home import Home
        d = TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path = Path(d.name)/"input"
        h = self.h = Home.__new__(Home)
        h.output = Path(d.name)/"test"
        h.closing = Event()
        h.clock_ticks = lambda: 400
        h.pointer = SimpleQueue()
        h.next_touch_tick = 0
        h.navigation_ready = True
        h.touch = SimpleNamespace(pending=None)
        h.irq_controller = SimpleNamespace(pending=lambda: False)
        self.received = []
        h.submit_input = lambda sample, tick: self.received.append((sample,tick))

    def test_idle_without_irq(self):
        for command in ("", "tap 800 0", "end"):
            if command:
                self.path.write_text(command, encoding="ascii")
            with self.assertRaises(Empty):
                self.h.service_idle_touch(0)
            self.assertEqual(self.h.closing.is_set(), command == "end")
            self.assertFalse(self.path.exists())
        self.assertEqual(self.received, [])

    def test_normal_contact_and_release(self):
        self.path.write_text("tap 130 435", encoding="ascii")
        for _ in range(13):
            self.h.service_idle_touch(0)
        self.assertEqual(self.received, [((130,435,True),400)]*12+[((130,435,False),400)])
        with self.assertRaises(Empty):
            self.h.service_idle_touch(0)

    def test_both_gear_edges_before_ready(self):
        h = self.h
        h.navigation_ready = False
        gears = []
        h.irq_controller.pending = lambda: bool(gears)
        h.micom = SimpleNamespace(report_rear_view=gears.append)
        for command in ("rear", "clear"):
            self.path.write_text(command, encoding="ascii")
            h.service_idle_touch(0)
        self.assertEqual(gears, [True,False])
        self.assertEqual(self.received, [])
