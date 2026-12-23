import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from gd13my_camera import CameraIsp
from oasis74_camera import observe, state


class Acquisition(unittest.TestCase):
    def test_read_only_and_not_equivalent_to_frame_delivery(self):
        cam = CameraIsp()
        cam.write(cam.CTRL, 4, cam.CCDC_CLOCK)
        cam.write(cam.PCR, 4, cam.CAPTURE_ON)
        cam.write(cam.SYN_MODE, 4, cam.CAPTURE_WRITE)
        cam.write(cam.ADDRESS, 4, 4096)
        cam.write(cam.STRIDE, 4, 1440)
        before = bytes(cam.data)
        row = state(cam)
        self.assertTrue(all(row[k] for k in ("lock", "on", "clock", "write")))
        self.assertEqual((row["frames"], row["active"], row["irq"]), (0, False, 0))
        self.assertEqual(bytes(cam.data), before)
        cam.decoder.signal = False
        self.assertFalse(state(cam)["lock"])

    def test_transition_edges_survive_poll_budget(self):
        g = SimpleNamespace(rear_camera=CameraIsp(), display=SimpleNamespace(uyvy=[]),
                            contains_ram=Mock(), clock_ticks=Mock(return_value=0),
                            record=Mock(), starts=2, irq_counts={37: 8})
        observe(g, "request")
        g.clock_ticks.return_value = 256
        observe(g)
        self.assertEqual(g.record.call_count, 1)
        g.rear_camera.frames += 1
        g.clock_ticks.return_value = 512
        observe(g)
        g.samples74 = 128
        g.clock_ticks.return_value = 1024
        g.rear_camera.frames += 1
        observe(g)
        observe(g, "failure")
        self.assertEqual(g.record.call_count, 3)
        self.assertEqual(g.record.call_args.kwargs["isp"]["frames"], 2)
        self.assertEqual(g.record.call_args.kwargs["edge"], "failure")
