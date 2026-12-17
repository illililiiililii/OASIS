"""Optional PC research: hash the already composed RGB confirmation region.

The normal viewer remains unchanged. This may be used only after capture_rgb
sets _last_scanout and _last_capture together; uncertain states fall back.
"""
from hashlib import sha256

import gd13my_display as display_module


def calibration_contact(display, visited):
    scanout = display._last_scanout
    capture = display._last_capture
    if (len(visited) != len(display_module.CALIBRATION_POINTS) or scanout is None or
            scanout[-1] or scanout[0][1:3] != (800, 480) or capture is None):
        return display_module.LcdDisplay.calibration_contact(display, visited)
    frame = capture[1]
    pixel_bytes = 800 * 480 * 3
    if not isinstance(frame, (bytes, bytearray)) or len(frame) < pixel_bytes:
        return display_module.LcdDisplay.calibration_contact(display, visited)
    if any(display.scanout_pixel(scanout, x, y) != 0xffff
           for x, y in ((18, 18), (18, 461), (781, 461))):
        return None
    rgb = memoryview(frame)[len(frame) - pixel_bytes:]
    digest = sha256()
    for y in range(18, 82):
        start = (y * 800 + 570) * 3
        digest.update(rgb[start:start + 228 * 3])
    return (400, 230) if digest.hexdigest() == display_module.CALIBRATION_CONFIRM else None
