"""Compare PC RGB565 key paths only; not a boot or display-FPS benchmark."""
import argparse
import hashlib
import json
import random
import statistics
import sys
from pathlib import Path
from time import perf_counter, process_time
from oasis_rgb565_key import KeyBlender


def baseline(front, fs, back, bs, width, height, key, match):
    key_bytes = key.to_bytes(2, 'little')
    low, high = (bytes(255 if v == b else 0 for v in range(256)) for b in key_bytes)
    selector = bytearray(width * 2)
    rows = []
    for y in range(height):
        pixels = front[y * fs:y * fs + width * 2]
        if key_bytes in pixels:
            if pixels == key_bytes * width:
                pixels = back[y * bs:y * bs + width * 2]
            else:
                matches = match(pixels, low, high)
                if matches:
                    underlay = back[y * bs:y * bs + width * 2]
                    selector[::2] = selector[1::2] = matches.to_bytes(width, 'little')
                    fg, bg = int.from_bytes(pixels, 'little'), int.from_bytes(underlay, 'little')
                    pixels = (fg ^ ((fg ^ bg) & int.from_bytes(selector, 'little'))).to_bytes(width * 2, 'little')
        rows.append(pixels)
    return b''.join(rows)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--baseline-tools', type=Path, required=True)
    p.add_argument('--dll', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    sys.path.insert(0, str(a.baseline_tools.resolve()))
    from gd13my_display import rgb565_key_matches
    native = KeyBlender(a.dll.resolve()).blend
    width, height, fs, bs, key = 800, 480, 3200, 1600, 0x12a5
    rng = random.Random(1037)
    front = bytearray(rng.randbytes((height - 1) * fs + width * 2))
    back = bytes(rng.randbytes((height - 1) * bs + width * 2))
    cases = {}
    for mode in ('none', 'sparse', 'mixed', 'all'):
        frame = bytearray(front)
        for y in range(height):
            for x in range(width):
                pos = y * fs + 2 * x
                if mode == 'all' or (mode == 'mixed' and (x + y) & 1) or (mode == 'sparse' and x % 100 == 0):
                    frame[pos:pos + 2] = key.to_bytes(2, 'little')
                elif frame[pos:pos + 2] == key.to_bytes(2, 'little'):
                    frame[pos] ^= 1
        frame = bytes(frame)
        expected = baseline(frame, fs, back, bs, width, height, key, rgb565_key_matches)
        rows = []
        for is_native in (False, True, True, False, False, True):
            start, start_cpu = perf_counter(), process_time()
            result = (native(frame, fs, back, bs, width, height, key) if is_native else
                      baseline(frame, fs, back, bs, width, height, key, rgb565_key_matches))
            wall, cpu = perf_counter() - start, process_time() - start_cpu
            if result != expected:
                raise ValueError('output differs from be263ae scanout')
            rows.append({'native': is_native, 'wall_s': wall, 'cpu_s': cpu})
        summary = {('native' if n else 'baseline'): statistics.median(r['wall_s'] for r in rows if r['native'] == n)
                   for n in (False, True)}
        cases[mode] = {'input_sha256': hashlib.sha256(frame + back).hexdigest(),
                       'output_sha256': hashlib.sha256(expected).hexdigest(), 'rows': rows,
                       'median_wall_s': summary}
    with a.out.open('x', encoding='utf-8') as out:
        json.dump({'scope': 'synthetic RGB565 key packing only; no guest, rendering, FPS or boot claim',
                   'baseline_display_sha256': hashlib.sha256((a.baseline_tools / 'gd13my_display.py').read_bytes()).hexdigest(),
                   'native_library_sha256': hashlib.sha256(a.dll.read_bytes()).hexdigest(),
                   'cases': cases},
                  out, indent=2)
    print(json.dumps({name: data['median_wall_s'] for name, data in cases.items()}))


if __name__ == '__main__':
    main()
