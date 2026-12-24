"""Capture the first ISP edges independently of AAP traffic. No guest writes."""
from copy import copy
from hashlib import sha256

from av9_lcd import camera_number, lcd_pixels
from gd13my_countdown import DURATION, FPS
from oasis74_camera import overlay_geometry73, state


class FirstField:
    def __init__(self, run):
        self.run = run
        self.base = run.rear_camera.frames
        self.seen = set()
        self.budget = 16

    def __call__(self, edge):
        run = self.run
        isp, display = run.rear_camera, copy(run.display)
        seq = isp.frames - self.base
        if not 1 <= seq <= 8 or not self.budget:
            return
        self.budget -= 1
        tick = run.clock_ticks()
        planes = overlay_geometry73(display, run.contains_ram)
        info, pixels = display.capture_rgb(run.cpu.mem_read, run.contains_ram)
        number = digest = None
        if pixels and (info['width'], info['height']) == (800, 480):
            number = camera_number(lcd_pixels((800, 480), pixels))
            digest = sha256(pixels[-1152000:]).hexdigest()
        expected = isp.last_index % (DURATION * FPS)
        if number == expected:
            self.seen.add(number)
        run.record('camera75', edge=edge, tick75=tick, seq=seq, epoch=run.starts,
                   isp=state(isp), dma=isp.last_dma, planes=planes,
                   alpha=display.global_alpha, key=display.color_key,
                   asserted=isp.irq_pending(), status=isp.read(isp.IRQ_STATUS, 4),
                   expected=expected, number=number, rgb=digest)
        if edge == 'w1c' and len(self.seen) >= 2:
            isp.frame_observer = None
