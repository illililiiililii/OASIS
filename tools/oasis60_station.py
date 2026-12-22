"""Local, read-only review of CE LCD snapshots and emulator session receipts."""
import argparse
import io
import json
from pathlib import Path

from PIL import Image, ImageChops
from oasis58_review import retirement60, anomalies61, pictures61


def lcd(path):
    with open(path, 'rb') as f:
        data = f.read(2_000_001)
    if len(data) > 2_000_000:
        raise ValueError("oversize LCD")
    with Image.open(io.BytesIO(data), formats=['PNG']) as im:
        if im.size != (800, 480) or im.n_frames != 1 or im.mode not in ('RGB', 'RGBA'):
            raise ValueError("expected single 800x480 RGB LCD")
        if im.mode == 'RGBA' and im.getextrema()[3] != (255,255):
            raise ValueError("ambiguous alpha")
        return im.convert('RGB')


def compare(before, after):
    # Region totals only. Never copy maps, text, logs or packet content to stdout.
    diff = ImageChops.difference(lcd(before), lcd(after))
    r, g, b = diff.split()
    changed = ImageChops.lighter(ImageChops.lighter(r, g), b)
    boxes = dict(header=(0,0,800,60), map=(0,60,400,480),
                 panel=(400,60,800,368), shortcuts=(400,368,800,480))
    return {key: sum(changed.crop(box).histogram()[1:]) for key, box in boxes.items()}


def session(events):
    rows = []
    with open(events, 'rb') as f:
        while line := f.readline(65537):
            if len(line) > 65536 or len(rows) >= 8192:
                raise ValueError("trace exceeds local review limit")
            rows.append(json.loads(line))
    audit = retirement60(rows)
    result = dict(sw=0, dsp=0, last_visible=None, retirement=audit, anomalies=anomalies61(rows))
    if any(row['event']=='primary61' for row in rows):
        result['inventory']=pictures61(rows)
        if result['inventory']['errors'] or result['inventory']['unknown']:
            result['anomalies'].append('DSP inventory')
    for row in rows:
        if row['event'] in ('sw58', 'ack') and row['lcd']['visible']:
            mode = 'sw' if row['event']=='sw58' else 'dsp'
            result[mode] += 1
            result['last_visible'] = mode
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--lcd', nargs=2, type=Path)
    p.add_argument('--events', type=Path)
    args = p.parse_args()
    if not (args.lcd or args.events):
        p.error('provide --lcd BEFORE AFTER or --events EVENTS')
    out = {}
    if args.lcd:
        out['changed_pixels'] = compare(*args.lcd)
    if args.events:
        data = out['session'] = session(args.events)
    print(json.dumps(out))
    if args.events and (data['anomalies'] or data['retirement']['errors'] or not data['retirement']['balanced']):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
