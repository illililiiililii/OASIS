"""Full synthetic capture comparison; never starts a viewer or guest."""
import argparse
import hashlib
import json
import statistics
import struct
from pathlib import Path
from time import perf_counter, process_time
from types import SimpleNamespace

from test_oasis_rgb565_viewer import Memory, display, FRONT, W, H, KEY
from view_gd13my import configure_native_rgb565


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--dll', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    cases = {}
    for mode in ('none', 'sparse', 'mixed', 'all'):
        cpu, baseline, native = Memory(), display(), display()
        helper = configure_native_rgb565(SimpleNamespace(cpu=cpu, display=native), a.dll.resolve())
        if helper is None:
            raise RuntimeError('native helper unavailable')
        for y in range(H):
            for x in range(W):
                pos = y * 3200 + x * 2
                keyed = mode == 'all' or (mode == 'mixed' and (x + y) % 2 == 1) or (mode == 'sparse' and x % 100 == 0)
                cpu.data[FRONT][pos:pos + 2] = struct.pack('<H', KEY if keyed else 0xf800)
        rows = []
        for repeat in range(3):
            # Force a real one-pixel change; both paths see the same snapshot.
            cpu.data[FRONT][0:2] = struct.pack('<H', 0x001f if repeat % 2 else 0x07e0)
            results = {}
            for name in (('baseline', 'native') if repeat != 1 else ('native', 'baseline')):
                d = baseline if name == 'baseline' else native
                start, start_cpu = perf_counter(), process_time()
                results[name] = d.capture_rgb(cpu.mem_read, cpu.contains)
                rows.append({'mode': name, 'wall_s': perf_counter() - start,
                             'cpu_s': process_time() - start_cpu})
            if results['baseline'] != results['native']:
                raise ValueError('full capture report or RGB PPM mismatch')
        same = native.capture_rgb(cpu.mem_read, cpu.contains)
        calls = helper.calls
        if same != baseline.capture_rgb(cpu.mem_read, cpu.contains) or helper.calls != calls:
            raise ValueError('unchanged-frame cache mismatch')
        cases[mode] = {'output_sha256': hashlib.sha256(same[1]).hexdigest(), 'rows': rows,
                       'native_calls': calls, 'unchanged_extra_calls': helper.calls - calls,
                       'median_wall_s': {n: statistics.median(r['wall_s'] for r in rows if r['mode'] == n)
                                         for n in ('baseline', 'native')}}
    with a.out.open('x', encoding='utf-8') as out:
        json.dump({'scope': 'synthetic full RGB565 capture; not guest or FPS',
                   'dll_sha256': hashlib.sha256(a.dll.read_bytes()).hexdigest(), 'cases': cases}, out, indent=2)
    print(json.dumps({name: value['median_wall_s'] for name, value in cases.items()}))


if __name__ == '__main__':
    main()
