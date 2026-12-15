"""Host-only DSS register fixture for synchronous stock UYVY scanout."""
from hashlib import sha256
from gd13my_display import (CONTROL, DISPC, GFX_ATTRIBUTES, GFX_BA0, GFX_PIXEL_INC,
                            GFX_ROW_INC, GFX_SIZE, VIDEO_PLANES, LcdDisplay, scanout_png)


def capture(pool, width, height, plane, output=None):
    # A fresh isolated display has no DMB/camera owner. Never attach this
    # synthetic register layout to a running guest or a physical display.
    if plane not in (1, 2) or (width, height) != (800, 480):
        raise ValueError('requires the native 800x480 fixture')
    display = LcdDisplay()
    base = VIDEO_PLANES[plane-1]
    size = (height-1) << 16 | (width-1)
    span = width*height*2
    video = 0x83700000
    gfx = 0x83a00000
    ram = memoryview(pool).cast('B')
    for reg, value in ((GFX_BA0, gfx), (GFX_SIZE, size), (GFX_ATTRIBUTES, 0x0d),
                       (GFX_ROW_INC, 1), (GFX_PIXEL_INC, 1), (base, video),
                       (base+8, 0), (base+12, size), (base+16, 0x17),
                       (base+28, 1), (base+32, 1), (base+40, size), (CONTROL, 0x21)):
        display.write(DISPC+reg, 4, value)

    def contains(pa, n):
        return pa in (video, gfx) and n == span

    def read(pa, n):
        if not contains(pa, n):
            raise ValueError('unexpected plane')
        offset = pa-0x82800000
        return ram[offset:offset+n] if pa == video else bytes(n)

    report, frame = display.capture_rgb(read, contains)
    if report.get('uyvy_planes') != 1 or not frame:
        raise ValueError(report)
    if output:
        with output.open('xb') as dst:
            dst.write(scanout_png(width, height, frame))
    return sha256(frame).hexdigest()
