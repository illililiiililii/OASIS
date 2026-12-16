"""Compare final emulator PNGs, excluding the changing on-screen clock."""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageChops


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('images', type=Path, nargs='+')
    args = parser.parse_args()
    rows = []
    images = []
    for path in args.images:
        with Image.open(path) as img:
            im = img.convert('RGB')
            if im.size != (800, 480):
                raise ValueError(f'{path}: unexpected dimensions')
            # The RTC-derived clock is not a deterministic pixel input across runs.
            im.paste((0, 0, 0), (0, 0, 125, 110))
            data = im.tobytes()
            images.append(im)
            rows.append({'image': path.name, 'sha256_clock_masked': hashlib.sha256(data).hexdigest()})
    pairs = []
    for i, first in enumerate(images):
        for j in range(i + 1, len(images)):
            difference = ImageChops.difference(first, images[j])
            pixel_count = sum(1 for pixel in difference.getdata() if pixel != (0, 0, 0))
            pairs.append({'first': rows[i]['image'], 'second': rows[j]['image'],
                          'changed_pixels': pixel_count, 'bbox_xyxy': difference.getbbox()})
    print(json.dumps({'scope': 'final LCD capture only, clock area excluded; '
                                'hash agreement does not prove intermediate frames or real LCD',
                      'excluded_rectangle_xyxy': [0, 0, 125, 110], 'images': rows,
                      'pairs': pairs}, indent=2))


if __name__ == '__main__':
    main()
