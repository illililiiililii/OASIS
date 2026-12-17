"""Probe-only baseline for the original per-pixel confirmation path."""


def install_legacy_calibration(display_class):
    original = display_class.calibration_contact

    def legacy(display, visited):
        capture = display._last_capture
        display._last_capture = None
        try:
            return original(display, visited)
        finally:
            display._last_capture = capture

    display_class.calibration_contact = legacy
    return original
