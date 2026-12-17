"""Interpret the pinned .061 touch driver's synthetic SPI reply.

The driver reports status 3 only for the 0xc1 prefix and 1 otherwise.
This says what the driver reports, not whether GWES accepted a target.
"""


def decode_driver_reply(raw):
    raw &= 0xffffffff
    status = 3 if raw & 0xff000000 == 0xc1000000 else 1
    x = ((raw >> 12) & 0x300) | ((raw >> 8) & 0xff)
    y = ((raw >> 8) & 0x300) | (raw & 0xff)
    return status, x, y
