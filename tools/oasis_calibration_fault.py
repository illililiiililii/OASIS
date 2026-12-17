"""Opt-in, synthetic contact loss for the USB-free calibration probe only.

This deliberately changes virtual input. It is never a hardware-success or
performance comparison and must not be used in the normal viewer.
"""
from oasis_touch_decode import decode_driver_reply


class DropOneContactBurst:
    def __init__(self, target=(160, 96), limit=35):
        self.target = target
        self.limit = limit
        self.dropped = 0

    def apply(self, raw):
        if self.dropped >= self.limit or raw & 0xff000000 not in (0xc0000000, 0xc1000000):
            return raw
        _, x, y = decode_driver_reply(raw)
        if (x, y) != self.target:
            return raw
        self.dropped += 1
        return 0


def isolated_retry_allowed(*, dropped, pending, queue_empty, held, visible, visited, already_retried):
    """Only the deliberate, fully consumed synthetic fault is eligible."""
    return (not already_retried and dropped == 35 and not pending and queue_empty and held is None
            and visible == (160, 96) and visible in visited)
