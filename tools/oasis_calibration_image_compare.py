"""Compare saved synthetic-fault and pre-existing calibration screenshots."""
import argparse
import json
from pathlib import Path

from PIL import Image, ImageChops


def compare(reference, candidate):
    with Image.open(reference) as source:
        first = source.convert('RGB')
    with Image.open(candidate) as source:
        second = source.convert('RGB')
    if first.size != (800, 480) or second.size != first.size:
        raise ValueError('Expected two 800x480 images')
    delta = ImageChops.difference(first, second)
    def target(image, x, y):
        return all(image.getpixel(point) == (0, 0, 0) for point in
                   ((x - 12, y), (x + 12, y), (x, y - 12), (x, y + 12)))
    return {'scope': 'saved PC images only; visual match does not establish common cause',
            'identical_pixels': delta.getbbox() is None,
            'difference_bbox': delta.getbbox(),
            'reference_targets': {str(y): target(first, 160, y) for y in (96, 132)},
            'candidate_targets': {str(y): target(second, 160, y) for y in (96, 132)}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference', type=Path)
    parser.add_argument('candidate', type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.reference, args.candidate), indent=2))


if __name__ == '__main__':
    main()
