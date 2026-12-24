import unittest
from gd13my_camera import CameraIsp


class FieldEvents(unittest.TestCase):
    def test_isp_notification_order(self):
        cam = CameraIsp(now=lambda: 0)
        events = []
        for reg, value in ((cam.PCR, 1), (cam.SYN_MODE, cam.CAPTURE_WRITE),
                           (cam.CTRL, cam.CCDC_CLOCK), (cam.STRIDE, 1440),
                           (cam.HORZ_INFO, 1439), (cam.VERT_LINES, 239),
                           (cam.FIELD_OFFSET, 0x249), (cam.ADDRESS, 4096),
                           (cam.IRQ_ENABLE, cam.FRAME_IRQ)):
            cam.write(reg, 4, value)
        cam.frame_observer = lambda edge: events.append(
            (edge, cam.frames, cam.completed_irqs, cam.irq_pending()))
        def store(pa, data):
            events.append((pa, len(data), cam.irq_pending()))
        cam.service(lambda *_: False, store)
        self.assertEqual(events, [])
        self.assertEqual(cam.rejected, 1)
        cam.started = None
        cam.last_index = -1
        cam.service(lambda *_: True, store)
        cam.write(cam.IRQ_STATUS, 4, cam.ERROR_IRQ)
        cam.write(cam.IRQ_STATUS, 4, cam.FRAME_IRQ)
        cam.write(cam.IRQ_STATUS, 4, cam.FRAME_IRQ)
        self.assertEqual(events, [(4096, 691200, False), ('dma', 1, 0, True),
                                  ('w1c', 1, 1, False)])
