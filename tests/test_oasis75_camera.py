import unittest
from gd13my_camera import CameraIsp


class FieldEvents(unittest.TestCase):
    def test_ignore_rgb565_pitch_padding(self):
        from types import SimpleNamespace
        from oasis75_camera import key_count
        pitch = 1632
        pixels = (bytes(1600)+b'\x18\xf8'*16)*479 + b'\x18\xf8'+bytes(1598)
        display = SimpleNamespace(active=True, color_key=0xf818,
            layout=lambda *_: ((4096,800,480,pitch,len(pixels)),None))
        run = SimpleNamespace(cpu=SimpleNamespace(mem_read=lambda *_: pixels), contains_ram=None)
        self.assertEqual(key_count(display, run), 1)

    def test_manager_observer_keeps_eight_pairs(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        from oasis75_camera import FirstField
        for minimum,last in ((0,2),(8,8)):
            camera=SimpleNamespace(frames=0,last_index=0,last_dma=None,
                                   irq_pending=lambda:False,read=lambda *_:0,IRQ_STATUS=0)
            display=SimpleNamespace(active=None,color_key=None,global_alpha=None,
                layout=lambda *_:(None,None),capture_rgb=lambda *_:({},None))
            rows=[]
            run=SimpleNamespace(rear_camera=camera,display=display,starts=1,
                clock_ticks=lambda:1,contains_ram=None,cpu=SimpleNamespace(mem_read=None),
                record=lambda _,**r:rows.append((r['seq'],r['edge'])))
            probe=FirstField(run,trace_frames=64)
            probe.minimum_pairs=minimum
            camera.frame_observer=probe
            # Two numbers already acquired. Completion must remain on W1C.
            with patch('oasis75_camera.overlay_geometry73',return_value=[]), \
                 patch('oasis75_camera.state',return_value={}):
                for i in range(1,last+1):
                    camera.frames=i
                    probe.seen.add(i)
                    probe('dma')
                    self.assertIs(camera.frame_observer,probe)
                    probe('w1c')
                    if i<last:
                        self.assertIs(camera.frame_observer,probe)
                self.assertIsNone(camera.frame_observer)
                self.assertEqual(len(rows),2*last)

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

    def test_acquisition_requires_real_irq_and_visible_sequence(self):
        from oasis75_camera import acquisition, STOCK_KEY_PIXELS, STOCK_PRIMARY
        from copy import deepcopy
        pa = 0x84177000
        rows = [dict(event='capture74', edge='request', epoch=1, ticks=0,
                     isp=dict(frames=0, rejected=0, irq=0))]
        for i in range(2):
            for n, edge in enumerate(('dma','w1c')):
                rows.append(dict(event='camera75', edge=edge, epoch=1, seq=i+1,
                    dma=dict(address=hex(pa), height=576, pitch=1440, clocks=1440,
                             field_lines=288, field_offset='0x249'),
                    isp=dict(address=pa, pitch=1440, active=True, lock=True,
                             on=True, write=True, clock=True, frames=i+1,
                             rejected=0, irq=i+n),
                    planes=[dict(vid=2, pa=pa, dest=[0,0,800,480],
                                 source=[700,476], stride=1440, span=685400)],
                    tick75=i*100+n, status=0 if n else 256, asserted=not n,
                    number=i, expected=i, keys=STOCK_KEY_PIXELS, key=0xf818, primary565=STOCK_PRIMARY))
        rows.append(dict(event='clear', numbers=2))
        self.assertEqual(acquisition(rows)[0]['limit'], '0x84241800')
        for index, key, val in [(2,'status',256), (3,'number',0), (4,'keys',0),
                                (1,'keys',296777), (4,'primary565','0'*64),
                                (2,'key',None), (2,'key',123)]:
            bad = deepcopy(rows)
            bad[index][key] = val
            with self.assertRaises(ValueError):
                acquisition(bad)
        with self.assertRaises(ValueError):
            acquisition(rows[:1]+rows[2:])
        with self.assertRaises(ValueError):
            acquisition(rows[:-1])
        for r in rows[1:-1]:
            r['dma']['address'] = '0x84750000'
            r['isp']['address'] = r['planes'][0]['pa'] = 0x84750000
        with self.assertRaises(ValueError):
            acquisition(rows)
