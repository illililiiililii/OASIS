"""Compare MMC STAT reads using a fixed prior source and the current source.

This is a host microbenchmark, not a guest boot or storage performance test.
"""
import argparse
import json
import subprocess
import tempfile
import types
from statistics import median
from time import perf_counter

from gd13my_mmio import ReadOnlyHsMmc

BASELINE = '0e44ccf'


def load_baseline():
    source = subprocess.check_output(['git', 'show', BASELINE + ':tools/gd13my_mmio.py'])
    module = types.ModuleType('mmio_baseline')
    exec(compile(source, BASELINE + ':tools/gd13my_mmio.py', 'exec'), module.__dict__)
    return module.ReadOnlyHsMmc


def run(card_type, count):
    with tempfile.TemporaryFile() as image:
        image.write(bytes(512))
        image.flush()
        card = card_type(image)
        total = 0
        start = perf_counter()
        for i in range(count):
            if not i & 1023:
                card.set_status(card.TC | card.BRR)
            total ^= card.read(0x130, 4)
        elapsed = perf_counter() - start
        return elapsed, total, bytes(card.data)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', required=True)
    parser.add_argument('--count', type=int, default=250000)
    args = parser.parse_args()
    if args.count < 1:
        parser.error('count must be positive')
    baseline = load_baseline()
    durations = {'baseline': [], 'candidate': []}
    for order in ((0, 1), (1, 0), (0, 1)):
        results = {}
        for candidate in order:
            results[candidate] = run(ReadOnlyHsMmc if candidate else baseline, args.count)
        if results[0][1:] != results[1][1:]:
            raise RuntimeError('status or register bytes differ')
        durations['baseline'].append(results[0][0])
        durations['candidate'].append(results[1][0])
    with open(args.out, 'x', encoding='utf-8') as out:
        json.dump({'baseline_commit': BASELINE, 'count': args.count,
                   'scope': 'isolated Python MMC STAT read; not guest or boot time',
                   'durations_s': durations,
                   'median_s': {k: median(v) for k, v in durations.items()}}, out, indent=2)


if __name__ == '__main__':
    main()
