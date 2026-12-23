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
