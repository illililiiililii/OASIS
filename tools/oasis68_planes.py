"""Bounded PC-only scanline evidence. Never changes the handoff verdict."""

from hashlib import sha256


def lines(rgb):
    if not rgb or len(rgb) < 1152000:
        return ()
    view = memoryview(rgb)[-1152000:]
    return tuple(sha256(view[i : i + 2400]).digest() for i in range(0, 1152000, 2400))


def classify(prior, current, final):
    if not (len(prior) == len(current) == len(final) == 480):
        return {"unavailable": True}
    # Exclude the changing FM header just like the independently verified body.
    sums = {"shared": 0, "old": 0, "new": 0, "other": 0}
    for i in range(75, 480):
        p, c, f = prior[i], current[i], final[i]
        key = (
            "shared"
            if p == c == f
            else "old"
            if p == c
            else "new"
            if c == f
            else "other"
        )
        sums[key] += 1
    if sums["other"]:
        # Keep inclusive LCD coordinates only. A partial redraw can span
        # multiple bands. No inference of ownership from a matching colour.
        bands = []
        for i in range(75, 480):
            if current[i] in (prior[i], final[i]):
                continue
            if bands and bands[-1][1] + 1 == i:
                bands[-1][1] = i
            else:
                bands.append([i, i])
        sums["other_bands69"] = bands
    return sums


def fm_strip(rgb):
    """The recurring s72c mismatch band in the primary plane, never written to disk."""
    if not rgb or len(rgb) < 1152000:
        return None
    return bytes(memoryview(rgb)[-1152000:][123 * 2400 : 173 * 2400])


def strip_delta(before, after):
    from PIL import Image, ImageChops

    if not before or not after:
        return None
    a, b = (Image.frombytes("RGB", (800, 50), data) for data in (before, after))
    box = ImageChops.difference(a, b).getbbox()
    if box:
        left, top, right, bottom = box
        return [left, top + 123, right - 1, bottom + 122]
    return []


def finish(trial, pixels):
    """Flush on the first verified FM body, even with no subsequent AA picture."""
    if not trial.pending68:
        return
    final = lines(pixels)
    for seq, rows in trial.pending68:
        evidence = classify(trial.rows68, rows, final)
        strip = getattr(trial, "fm_strips72", {}).pop(seq, None)
        if strip:
            evidence["band123_172_delta72"] = strip_delta(strip, fm_strip(pixels))
        trial.record("row-comparison68", seq=seq, **evidence)
    trial.pending68.clear()


TRANSITION72 = "4e4a39bd4f885ce9118339589c0752f0a4581ac54d026871dd1cbca42f17c1b7"


# Independently reconstructed .061 horizontal FM before the station
# glyphs are drawn. The header must match the later complete FM scanout.
FM_BODY74 = "1d327a4ca900f3872b38d3363392dcbb7a2de2e39264d2b4236943a63e7d8b37"


def fm_parts74(pixels):
    if not pixels or len(pixels) < 1152000:
        return None, None
    view = memoryview(pixels)[-1152000:]
    return sha256(view[:180000]).hexdigest(), sha256(view[180000:]).hexdigest()


def pending_fm74(trial, lcd, frame):
    if (trial.phase57 != 'fm' or not getattr(trial, 'fm_cycle67', False)
            or trial.rear_camera.started is not None or not getattr(trial, 'notarget61', False)
            or lcd.get('overlays') != 0 or 'vid' in lcd or not frame
            or lcd.get('lcd_rgb') != getattr(trial, 'base_fm74', None)
            or sha256(memoryview(frame)[-1152000:]).hexdigest() != lcd.get('lcd_rgb')):
        return False
    header, body = fm_parts74(frame)
    if body != FM_BODY74 or getattr(trial, 'fm_header74', header) != header:
        return False
    trial.fm_header74 = header
    return True


def observe_fm73(trial):
    """Sample FM independent of ACKs. Only retain a strip of the pinned stock image."""
    if trial.phase57 != "fm" or not getattr(trial, "fm_cycle67", False):
        return
    tick = trial.clock_ticks()
    if tick < getattr(trial, "next_fm73", 0):
        return
    trial.next_fm73 = tick + 1024
    info, rgb = trial.display.capture_rgb(trial.cpu.mem_read, trial.contains_ram)
    if (not rgb or len(rgb) < 1152000 or info.get("uyvy_planes")
            or (info["width"], info["height"]) != (800, 480)):
        return
    digest = sha256(memoryview(rgb)[-1152000:]).hexdigest()
    if digest == TRANSITION72 and getattr(trial, "strip73", None) is None:
        trial.strip73 = fm_strip(rgb)
        trial.record("stock-intermediate73", lcd=digest)
    if getattr(trial, "strip73", None) and trial.fm_body(rgb):
        trial.record("stock-delta73", box=strip_delta(trial.strip73, fm_strip(rgb)))
        trial.strip73 = None


def fm_paint73(trial, lcd, frame):
    """Exact base FM without station glyphs. Still requires the later full body."""
    return bool(
        trial.phase57 == "fm" and getattr(trial, "fm_cycle67", False)
        and getattr(trial, "notarget61", False)
        and trial.rear_camera.started is None
        and lcd.get("overlays") == 0 and "vid" not in lcd
        and lcd.get("lcd_rgb") == TRANSITION72
        and frame and len(frame) >= 1152000
        and sha256(memoryview(frame)[-1152000:]).hexdigest() == TRANSITION72
        and getattr(trial, "strip73", None) == fm_strip(frame)
    )


def overlay_geometry73(display, contains_ram):
    """Failure diagnostics only. No pixel reads and no inferred owner."""
    from gd13my_display import uyvy_layout

    planes = []
    for vid, regs in enumerate(display.uyvy, 1):
        if not regs:
            continue
        layout = uyvy_layout(regs, 800, 480, contains_ram)
        if layout:
            pa, x, y, w, h, sw, sh, stride, span = layout
            planes.append(dict(vid=vid, pa=pa, dest=[x, y, w, h],
                               source=[sw, sh], stride=stride, span=span))
    return planes
