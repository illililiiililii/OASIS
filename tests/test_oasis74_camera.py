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


class Handoff(unittest.TestCase):
    def test_pre_irq_boundary_in_virtual_isp(self):
        from gd13my_display import UYVY422
        from oasis74_camera import pre_capture
        for before_write in (True, False):
            cam = CameraIsp(now=lambda: 0)
            display = SimpleNamespace(uyvy=[])
            addr = 2216128512
            contains = lambda p, length: p == addr and 0 < length <= 691200
            g = SimpleNamespace(rear_camera=cam, display=display, contains_ram=contains,
                                clock_ticks=Mock(return_value=0), record=Mock(), starts=2,
                                irq_counts={37: 1}, notarget61=True, manual_rear72=True, phase57="rear")
            observe(g, "request")
            flags = UYVY422 << 1 | 1 | 32 | 64
            display.uyvy = [None, (addr, 0, 479 << 16 | 799, flags, 1, 1, 479 << 16 | 719)]
            g.clock_ticks.return_value = 256
            observe(g)
            if before_write:
                self.assertTrue(pre_capture(g, dict(overlays=1)))
            for off, value in ((cam.ADDRESS, addr), (cam.STRIDE, 1440), (cam.HORZ_INFO, 719),
                               (cam.FIELD_OFFSET, 0x249), (cam.VERT_LINES, 239),
                               (cam.CTRL, cam.CCDC_CLOCK), (cam.SYN_MODE, cam.CAPTURE_WRITE),
                               (cam.IRQ_ENABLE, cam.FRAME_IRQ), (cam.PCR, cam.CAPTURE_ON)):
                cam.write(off, 4, value)
            writes = []
            cam.service(contains, lambda p, data: writes.append((p, len(data))))
            self.assertEqual(writes, [(addr, 691200)])
            display.uyvy[1] = (addr, 0, 479 << 16 | 799, flags, 41, 1, 475 << 16 | 699)
            g.clock_ticks.return_value = 512
            if not before_write:
                self.assertTrue(pre_capture(g, dict(overlays=1)))
            observe(g)
            self.assertTrue(cam.irq_pending())
            self.assertEqual(g.pending74, (addr, 0, 0))
            cam.write(cam.IRQ_STATUS, 4, cam.FRAME_IRQ)
            g.clock_ticks.return_value = 768
            observe(g)
            self.assertFalse(hasattr(g, "pending74"))
            self.assertEqual(g.record.call_args.kwargs['edge'], 'acquired')
            self.assertFalse(pre_capture(g, dict(overlays=1)))

    def test_camera_requires_dma_irq_crop_and_numbered_release(self):
        from hashlib import sha256
        from oasis58_review import pictures61
        raw = dict(vid=2, pa=4096, dest=[0, 0, 800, 480], source=[720, 480], stride=1440, span=691200)
        crop = dict(raw, source=[700, 476], span=685400)
        isp = dict(lock=True, clock=False, write=False, on=False, active=False, frames=100, irq=97, rejected=0)
        active = dict(isp, clock=True, write=True, on=True, active=True, frames=103, irq=98,
                      address=4096, pitch=1440)
        begin = dict(event='capture74', edge='preroll', isp=isp, planes=[raw])
        dma = dict(event='capture74', edge='acquired', isp=active, planes=[crop])
        blank = dict(event='rear-preroll-transition', seq=1, owner='rear', pictures=1,
                     planes=1, no_target72=True,
                     lcd72=dict(overlays=1, lcd_rgb=sha256(bytes(1152000)).hexdigest()))
        def check(ready=dma, count=2, prior=begin, shown=blank):
            result = pictures61([dict(event='start58', decoder='dsp'),
                                 dict(begin, edge='request', planes=[]), prior, shown, ready,
                                 dict(event='clear', numbers=count), dict(event='end', pictures=1, retired=1)])
            return not (result['unknown'] or result['errors'])
        self.assertTrue(check())
        from oasis74_camera import setup_witness
        warm = dict(active, active=False, on=False, frames=92, irq=92)
        self.assertEqual(setup_witness(warm, 4096, warm, [raw]), (4096, 92, 92))
        for invalid in (dict(irq=91), dict(on=True), dict(address=8192), dict(pitch=1600)):
            other = dict(warm, **invalid)
            self.assertIsNone(setup_witness(other, 4096, other, [raw]))
        first = dict(active, frames=101, irq=97)
        self.assertEqual(setup_witness(isp, 4096, first, [crop]), (4096, 100, 97))
        for invalid in (dict(frames=102), dict(irq=98), dict(rejected=1), dict(address=8192)):
            self.assertIsNone(setup_witness(isp, 4096, dict(first, **invalid), [crop]))
        self.assertIsNone(setup_witness(isp, None, first, [crop]))
        self.assertFalse(check(count=1))
        self.assertFalse(check(shown=dict(blank, no_target72=False)))
        self.assertFalse(check(prior=dict(begin, planes=[crop])))
        for change in [dict(address=8192), dict(pitch=1600), dict(frames=100),
                       dict(irq=97), dict(on=False), dict(active=False)]:
            self.assertFalse(check(dict(dma, isp=dict(active, **change))))

    def test_fm_requires_matching_layers_and_subsequent_complete_fm(self):
        from oasis68_planes import TRANSITION72
        from oasis58_review import pictures61
        layers = dict(event='layers', ticks=9, pictures=1, primary=TRANSITION72, lcd=TRANSITION72)
        lcd = dict(overlays=1, vid=2, visible=False, plane_matches_lcd=False,
                   dsp_matches_plane=True, lcd_rgb=TRANSITION72)
        nav = dict(event='nav', fm=True, planes=0)
        def check(base=layers, image=lcd, done=nav):
            entry = dict(event='fm-covered-transition', ticks=9, pictures=1, seq=1,
                         planes=1, owner='fm', lcd72=image)
            result = pictures61([dict(event='start58', decoder='dsp'), base, entry, done,
                                 dict(event='end', pictures=1, retired=1)])
            return not (result['unknown'] or result['errors'])
        self.assertTrue(check())
        self.assertFalse(check(base=dict(layers, primary='wrong')))
        self.assertFalse(check(base=dict(layers, ticks=8)))
        self.assertFalse(check(image=dict(lcd, dsp_matches_plane=False)))
        self.assertFalse(check(done=dict(nav, planes=1)))
        self.assertFalse(check(done=dict(nav, fm=False)))

    def test_fm_header_must_be_reconfirmed(self):
        from oasis58_review import pictures61
        from oasis68_planes import FM_BODY74
        start = dict(event='start58', decoder='dsp')
        layers = dict(event='layers', ticks=20, pictures=1, primary='frame', lcd='frame')
        waiting = dict(event='fm-header-transition', owner='fm', ticks=20, pictures=1, seq=1,
                       planes=0, no_target72=True, lcd72=dict(overlays=0, lcd_rgb='frame'),
                       header='clock', body=FM_BODY74)
        confirmation = dict(event='fm-header-check74', header='clock', complete=True)
        nav = dict(event='nav', planes=0, fm=True)
        end = dict(event='end', pictures=1, retired=1)
        def check(proof, event=waiting):
            result = pictures61([start, layers, event, *proof, nav, end])
            return not (result['unknown'] or result['errors'])
        self.assertTrue(check([confirmation]))
        self.assertFalse(check([]))
        self.assertFalse(check([dict(confirmation, header='different')]))
        self.assertFalse(check([confirmation], dict(waiting, body='unrecognized')))
        self.assertFalse(check([confirmation], dict(waiting, no_target72=False)))
