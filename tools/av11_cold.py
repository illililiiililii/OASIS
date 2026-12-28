"""Require an explicit, pinned menu reference for the USB-free .061 observer."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import runpy
import sys

from PIL import Image

# Include both the stock and modified checks. The signatures share two pixels.
POINTS = ((40, 21), (12, 300), (500, 473), (721, 33), (45, 42), (61, 35), (596, 375))
# Stock menu without the transient NAVI VOLUME popup. Pinned independently
# in docs/testing/GD13MY_DEPLOYMENT_RECOVERY_AND_VID1.md (6424de7).
CLEAN_STOCK='da7348cf93aecd4637896f42d363f485560d547babb8a51a5fb60002425d72d4'
PINS = {'factory89': '6bffd3d4df6ee475ee1c12e2a1876ca94d88052e2e9f34b54b077f8ddeaf8dd1',
        'candidate': '59e73ddb71b8b0068d114fad3f55b5a4169518cc9d134b671befae1afe49e2cb',
        'rollback': 'a7cd15b0f14d9fa1c4ba6eea5ed686904217410b7b6e090a37bbac3c871d488c'}


def signature(raw):
    with Image.open(BytesIO(raw)) as image:
        if image.size != (800, 480) or image.mode != 'RGB':
            raise ValueError('Unexpected LCD format')
        return tuple((x, y, bytes(image.getpixel((x, y)))) for x, y in POINTS)


def reference(profile, path):
    raw = path.read_bytes()
    digest = sha256(raw).hexdigest()
    if profile=='factory89' and digest!=PINS[profile]:
        # The capture path uses GD13MY's scanout encoder. Recreate exactly its
        # entire byte stream from the independently pinned 800x480 reference.
        from gd13my_display import scanout_png
        pinned=Path('docs/research/gd13my-hardware-acceleration/oasis89/menu-factory89.png').read_bytes()
        if sha256(pinned).hexdigest()!=PINS[profile]:
            raise ValueError('Changed factory reference')
        with Image.open(BytesIO(pinned)) as image:
            frame=b'P6\n800 480\n255\n'+image.tobytes()
        if raw!=scanout_png(800,480,frame):
            raise ValueError('Wrong live factory LCD')
    elif digest != PINS[profile] and not (profile == 'rollback' and digest == CLEAN_STOCK):
        raise ValueError('Wrong menu reference')
    points=signature(raw)
    if profile=='factory89':
        with Image.open(BytesIO(raw)) as image:
            points+=tuple((295+x,413+y,bytes(image.getpixel((295+x,413+y))))
                          for x,y in ((29,26),(22,27),(100,11),(186,34),(150,46)))
    return points


if __name__ == '__main__':
    import verify_gd13my_oem_media as bench
    profile, path, observer, *args = sys.argv[1:]
    if '--without-usb' not in args or '--frame' not in args or '--stop-after' in args:
        raise ValueError('Cold observation only')
    frame = Path(args[args.index('--frame') + 1])
    if frame.parent.name == 'cold-candidate':
        raise ValueError('Legacy observer overrides this directory')
    bench.STOCK_MENU_PIXELS = reference(profile, Path(path))
    if profile=='rollback':
        # Match all seven pixels of either stock reference, never a mixed
        # subset. The parent still verifies the exact complete PNG afterward.
        other=Path(path).parent.parent/('coldret' if Path(path).parent.name=='coldfour' else 'coldfour')/'oem.png'
        alternate=reference(profile,other)
        if alternate==bench.STOCK_MENU_PIXELS:
            raise ValueError('Need both independent rollback references')
        bench.EXTRA_STOCK_MENU_PIXELS=(alternate,)
    sys.argv = [observer, *args]
    runpy.run_path(observer, run_name='__main__')
