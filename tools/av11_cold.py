"""Require an explicit, pinned menu reference for the USB-free .061 observer."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import runpy
import sys

from PIL import Image

# Include both the stock and modified checks. The signatures share two pixels.
POINTS = ((40, 21), (12, 300), (500, 473), (721, 33), (45, 42), (61, 35), (596, 375))
PINS = {'candidate': '59e73ddb71b8b0068d114fad3f55b5a4169518cc9d134b671befae1afe49e2cb',
        'rollback': 'a7cd15b0f14d9fa1c4ba6eea5ed686904217410b7b6e090a37bbac3c871d488c'}


def signature(raw):
    with Image.open(BytesIO(raw)) as image:
        if image.size != (800, 480) or image.mode != 'RGB':
            raise ValueError('Unexpected LCD format')
        return tuple((x, y, bytes(image.getpixel((x, y)))) for x, y in POINTS)


def reference(profile, path):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != PINS[profile]:
        raise ValueError('Wrong menu reference')
    return signature(raw)


if __name__ == '__main__':
    import verify_gd13my_oem_media as bench
    profile, path, observer, *args = sys.argv[1:]
    if '--without-usb' not in args or '--frame' not in args or '--stop-after' in args:
        raise ValueError('Cold observation only')
    frame = Path(args[args.index('--frame') + 1])
    if frame.parent.name == 'cold-candidate':
        raise ValueError('Legacy observer overrides this directory')
    bench.STOCK_MENU_PIXELS = reference(profile, Path(path))
    sys.argv = [observer, *args]
    runpy.run_path(observer, run_name='__main__')
