"""Manual virtual MICOM ownership exercise. Mix SafetyMixin before oasis_aa_guest.Run.

Requires the virtual streaming peer and --camera --rear-camera-source. This probe
never writes guest RAM, changes display registers, or grants itself focus.
"""
from copy import copy
import json
from time import monotonic

from av9_lcd import camera_number, lcd_pixels

HZ = 32768
CENTER = (400, 240, 10)


class SafetyMixin:
    def run_window(self, seconds):
        phone = self.phone_port
        if not self.camera or self.rear_camera is None:
            raise ValueError('requires virtual camera and rear-camera source')
        self.safety_events = []
        self.safety_state = 'waiting'
        self.safety_reverse = False
        self.safety_deadline = None
        original = phone.video_ack

        def on_ack():
            original()
            # Stop the producer synchronously. poll() may run again before the
            # next virtual board service tick. Keep pings and focus traffic alive.
            if phone.acks in (2, 3):
                phone.frames = phone.sent
                phone.video_paused = True
                self.safety_event('pause')

        phone.video_ack = on_ack
        try:
            return super().run_window(seconds)
        finally:
            phone.video_ack = original
            if self.safety_reverse:
                self.micom.report_rear_view(False)
                self.safety_event('aborted-reverse-cleared')
            report = dict(state=self.safety_state, events=self.safety_events)
            (self.output.parent/'aa-safety.json').write_text(json.dumps(report, indent=2), encoding='utf8')
            if self.safety_state != 'complete':
                raise RuntimeError('incomplete virtual reverse/touch test: ' + self.safety_state)

    def safety_event(self, event, **details):
        phone = self.phone_port
        row = dict(event=event, ticks=self.clock_ticks(), focus=phone.focus,
                   sent=phone.sent, ack=phone.acks, camera_frames=self.rear_camera.frames,
                   video_planes=self.display.uyvy, **details)
        self.safety_events.append(row)
        print('AA safety', row, flush=True)

    def safety_screen(self):
        from oasis_aa_guest import snapshot
        return snapshot(self, self.options.expected)

    def safety_number(self):
        display = copy(self.display)
        info, pixels = display.capture_rgb(self.cpu.mem_read, self.contains_ram)
        if pixels and (info['width'], info['height']) == (800, 480):
            return camera_number(lcd_pixels((800, 480), pixels))
        return None

    def safety_fail(self, reason):
        if self.safety_reverse:
            self.micom.report_rear_view(False)
            self.safety_reverse = False
        self.safety_event('failed', reason=reason, screen=self.safety_screen())
        self.safety_state = 'failed'
        self.closing.set()
        self.cpu.emu_stop()

    def poll_devices(self, cpu):
        super().poll_devices(cpu)
        if self.safety_state not in ('complete', 'failed'):
            self.safety_step()

    def submit_input(self, sample, ticks):
        super().submit_input(sample, ticks)
        # The normal gesture path resumes on hardware UP. Wait for the peer to
        # confirm the complete tap before releasing the fourth AU instead.
        if getattr(self, 'safety_state', None) == 'contact':
            self.phone_port.video_paused = True

    def safety_step(self):
        phone = self.phone_port
        state = self.safety_state
        now = self.clock_ticks()
        if self.safety_deadline is not None and now > self.safety_deadline:
            return self.safety_fail('timeout during ' + state)
        if state == 'waiting':
            if phone.acks < 2:
                return
            screen = self.safety_screen()
            if not screen['exact'] or phone.focus != 1 or phone.sent != 2:
                return self.safety_fail('missing projected second frame')
            self.safety_start = self.rear_camera.frames
            self.safety_reverse = True
            self.micom.report_rear_view(True)
            self.safety_event('reverse-requested', screen=screen)
            self.safety_state = 'preempt'
            self.safety_deadline = now + 10*HZ
        elif state == 'preempt':
            if phone.focus == 2:
                self.safety_event('focus-yielded')
                self.safety_state = 'rear'
                self.safety_hold = now + 3*HZ
                self.safety_deadline = now + 10*HZ
                self.safety_sample = now
                self.safety_numbers = []
        elif state == 'rear':
            if phone.focus != 2 or phone.sent != 2 or phone.acks != 2:
                return self.safety_fail('projection resumed during reverse')
            if now < self.safety_sample or self.rear_camera.frames <= self.safety_start:
                return
            self.safety_sample = now + HZ//5
            number = self.safety_number()
            if number is None:
                return
            if number not in self.safety_numbers:
                self.safety_numbers.append(number)
                if len(self.safety_numbers) <= 2:
                    self.safety_event('camera-visible', number=number, screen=self.safety_screen())
            if now >= self.safety_hold and len(self.safety_numbers) >= 2:
                self.micom.report_rear_view(False)
                self.safety_reverse = False
                self.safety_event('reverse-cleared', number=number)
                self.safety_state = 'return'
                self.safety_deadline = now + 12*HZ
        elif state == 'return':
            if phone.focus == 1:
                if phone.sent != 2 or phone.acks != 2:
                    return self.safety_fail('packet escaped hold')
                self.safety_event('focus-restored', screen=self.safety_screen())
                phone.frames = 3
                phone.video_paused = False
                self.safety_state = 'restore'
                self.safety_deadline = now + 20*HZ
        elif state == 'restore' and phone.acks == 3:
            screen = self.safety_screen()
            if phone.focus != 1 or not screen['exact'] or phone.in_flight is not None:
                return self.safety_fail('no fresh AA frame after camera')
            self.safety_event('projection-restored', screen=screen)
            self.safety_edge = len(phone.touches)
            # The peer adds an extra frame on UP if at its limit. Hold using
            # the existing pause flag and never ask for a fifth fixture AU.
            phone.gesture_queued = monotonic(), now
            self.contact((CENTER,))
            self.safety_event('tap-queued')
            self.safety_state = 'contact'
            self.safety_deadline = now + 12*HZ
        elif state == 'contact':
            if phone.focus != 1:
                return self.safety_fail('lost projection during contact')
            events = phone.touches[self.safety_edge:]
            if events and events[-1]['action'] == 1:
                if not self.touches_valid(events, False) or not all(self.at_point(e, CENTER) for e in events):
                    return self.safety_fail('unexpected center tap sequence')
                self.safety_event('tap-received', actions=[e['action'] for e in events])
                phone.frames = 4
                phone.video_paused = False
                self.safety_state = 'last'
                self.safety_deadline = now + 20*HZ
        elif state == 'last' and phone.acks == 4:
            screen = self.safety_screen()
            if phone.focus != 1 or not screen['exact']:
                return self.safety_fail('final AA frame missing')
            self.safety_event('last-frame', screen=screen)
            self.safety_state = 'complete'
