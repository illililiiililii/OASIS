"""Reuse the .061 AV clock art at native size. The artwork stays local."""
from hashlib import sha256
from itertools import groupby
from pathlib import Path
from struct import pack

from retheme_gd13my_gcf import AV, ARCHIVE_NAMES, app_files
from retheme_gd13my_native_layout import source_bitmap


def clock_assets():
    base = Path(__file__).resolve().parents[1] / 'build/native-faces-lcd/app/GD13MY'
    data = dict(app_files(*[(base/name).read_bytes() for name in ARCHIVE_NAMES]))[AV]
    if sha256(data).hexdigest() != '2374de95d1c48c406b132e225fbbfe2df0f56ad536585e24ab341ae553c13dc1':
        raise ValueError("Unexpected AV clock reference")
    face, am, pm = (source_bitmap(data, i) for i in (382,381,383))
    if face.size != (192,61) or am.size != (43,27) or pm.size != am.size:
        raise ValueError("Unexpected clock raster")
    def raster(image):
        for y in reversed(range(image.height)):
            for x in range(image.width):
                r,g,b = image.getpixel((x,y))
                if (r,g,b) == (255,0,197):
                    r,g,b = 25,46,82
                yield ((r>>3)<<11)|((g>>2)<<5)|(b>>3)
    # The two mode labels share the same clock background.
    body = face.crop((0,0,192,59))
    labels = [im.crop((0,0,42,27)) for im in (am,pm)]
    return {'av_clock63': b''.join(pack('<HH', sum(1 for _ in run), pixel)
                                    for image in [body,*labels]
                                    for pixel,run in groupby(raster(image)))}
