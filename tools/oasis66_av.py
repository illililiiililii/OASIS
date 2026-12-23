"""Opt-in enhanced PC resource preview, in memory only. No CE or FAT writes."""

from hashlib import sha256
from pathlib import Path
from struct import unpack_from

import oasis62_av as av
from PIL import Image, ImageChops
from retheme_gd13my_gcf import PHONE
from retheme_gd13my_native_layout import load_art, source_bitmap
from retheme_gd13my_remaining_ui import bitmap_words

PHONE58 = "94accd686f752a9dc928898fbae9814ce47ac3b63a67ff66add7a8c0e9857339"
LIST = (25, 163, 164)
SCAN = (520, 521, 523)
CALL = (20, 21, 23)
SHARED = {1: 26, 24: 155, 22: 25, 25: 163, 252: 170}


def source_pair():
    root = (
        Path(__file__).resolve().parents[1] / "build/native-capsules-release/app/GD13MY"
    )
    blobs = [(root / n).read_bytes() for n in av.base.ARCHIVE_NAMES]
    files = {n: b for n, b in av.base.app_files(*blobs) if n in (av.base.AV, PHONE)}
    return files[av.base.AV], files[PHONE]


def paint(data, patch, phone):
    # No resizing or recompression. Preserve both colour keys and row padding.
    index, count, base, shots = av.base.index_layout(data)
    out = bytearray(data)
    for n, image in patch.items():
        if not 0 <= n < count:
            raise ValueError("unindexed bitmap")
        pos = index + 20 * n
        if not phone and (
            n in av.base.AV_CAMERA_RESOURCES
            or any(data[pos : pos + 16] in shots[j] for j in av.base.AV_PROTECTED_SHOTS)
        ):
            raise ValueError("protected shot")
        start = base + unpack_from("<I", data, pos + 16)[0]
        first, last, w, h, stride = av.base.bitmap_layout(data, start)
        if (w, h) != image.size or stride != (w + 1) & ~1:
            raise ValueError("unexpected bitmap layout")
        dest = memoryview(out)[first:last].cast("H")
        for j, value in enumerate(bitmap_words(image)):
            i = j + (j // w) * (stride - w)
            if dest[i] not in av.KEYS and value not in av.KEYS:
                dest[i] = value
    return out


def render(media, phone):
    if (
        not __debug__
        or sha256(phone).hexdigest() != PHONE58
        or sha256(media).hexdigest() != av.base.ART
    ):
        raise ValueError("reviewed AV58 and BT source pair required")
    old, _ = av.render(media)
    if sha256(old).hexdigest() != av.DIGEST:
        raise ValueError("unexpected AV62")
    surface = load_art("surface", (800, 480)).crop((0, 80, 800, 407))
    tint = Image.blend(surface, av.gradient(surface.size, "#142640", "#0c1827"), 0.38)

    def panel(src):
        # Preserve the native frame, ruled edge, and every non-fill pixel.
        fill = Image.new("RGB", src.size, (24, 36, 57))
        outer = Image.new("RGB", src.size, (16, 24, 41))

        def same(a, b):
            r, g, b = ImageChops.difference(a, b).split()
            return ImageChops.lighter(r, ImageChops.lighter(g, b)).point(
                lambda v: 0 if v else 255
            )

        result = Image.composite(tint, src, same(src, outer))
        return Image.composite(Image.blend(tint, fill, 0.44), result, same(src, fill))

    changes = {n: panel(source_bitmap(old, n)) for n in LIST}
    empty = source_bitmap(old, 520)
    scan = source_bitmap(old, 521)
    # Every pixel of the factory search warning and progress frame stays intact.
    r, g, b = ImageChops.difference(empty, scan).split()
    ink = ImageChops.lighter(r, ImageChops.lighter(g, b)).point(
        lambda v: 255 if v else 0
    )
    shade = Image.blend(tint, empty, 0.26)
    changes[520] = shade
    changes[521] = Image.composite(scan, shade, ink)
    listing = source_bitmap(old, 523)
    dark = av.gradient(listing.size, "#1b3555", "#0a1626")
    changes[523] = Image.composite(
        listing, dark, listing.getchannel("B").point(lambda v: 255 if v > 80 else 0)
    )
    enhanced = paint(old, changes, False)
    bt = {n: panel(source_bitmap(phone, n)) for n in CALL}
    for dst, src in SHARED.items():
        if source_bitmap(phone, dst).tobytes() != source_bitmap(media, src).tobytes():
            raise ValueError("shared source changed")
        bt[dst] = source_bitmap(enhanced, src)
    return enhanced, paint(phone, bt, True)


if __name__ == "__main__":
    for blob in render(*source_pair()):
        print(len(blob), sha256(blob).hexdigest())
