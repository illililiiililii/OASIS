"""Require an AA touch round trip after an actual blue return frame."""
import sys
from av14_active import Active, trial

POINT = (315, 184, 10)


class Touch(Active):
    edge14 = None
    green14 = False

    def log_milestone(self, stage, **evidence):
        super().log_milestone(stage, **evidence)
        if stage == 'camera-projection-visible':
            phone = self.phone_port
            if self.edge14 is not None or phone.focus != 1 or not phone.after_reverse:
                raise ValueError('Unexpected return')
            self.stage = 'post-touch'
            self.edge14 = len(phone.touches)
            self.tick14 = self.clock_ticks()
            self.contact((POINT,))
            self.log13('touch_queued')

    def valid_post(self, events):
        return (len(events) >= 2 and events[0]['action'] == 0 and events[-1]['action'] == 1
                and all(r['action'] == 2 for r in events[1:-1])
                and all(self.at_point(r, POINT) for r in events))

    def touches_valid(self, touches, first):
        if self.edge14 is None:
            return super().touches_valid(touches, first)
        return (self.green14 and self.valid_post(touches[self.edge14:])
                and super().touches_valid(touches[:self.edge14], first))

    def inspect_projection(self):
        phone = self.phone_port
        if self.stage in ('post-touch', 'post-feedback'):
            if phone.focus != 1 or self.clock_ticks() - self.tick14 > 12*32768:
                raise RuntimeError('Lost AA focus or post-return touch deadline')
            if self.stage == 'post-touch':
                if self.valid_post(phone.touches[self.edge14:]) and phone.in_flight is None:
                    self.log13('touch_up_received')
                    self.stage = 'post-feedback'
                    self.feedback14 = phone.sent
                    phone.after_reverse = False
                    phone.frames = max(phone.frames, phone.sent + 2)
            elif phone.acks > self.feedback14:
                pixels = self.projection_pixels()
                if pixels and all(r < 35 and g > 210 and b < 35 for r, g, b in pixels):
                    self.green14 = True
                    self.log13('touch_green_lcd')
                    self.stage = 'drain'
        return super().inspect_projection()


if __name__ == '__main__':
    trial.VirtualTiming = Touch
    if sys.argv[1] not in trial.ACTIVE_BUILDS:
        raise ValueError('Require matched active build')
    sys.exit(trial.main(*sys.argv[1:]))
