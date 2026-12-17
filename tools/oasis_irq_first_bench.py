"""Synthetic ordered IRQ sampler benchmark, not a WinCE speed test."""
import argparse
import json
from statistics import median
from time import perf_counter
from gd13my_mmio import OmapIntc
from oasis_irq_first_research import first_pending


class Source:
    def __init__(self, value):
        self.value = value
        self.count = 0

    def irq_pending(self):
        self.count += 1
        return self.value


def run(iterations, candidate):
    sources = {i: Source(i == 2) for i in range(6)}
    intc = OmapIntc(sources)
    intc._irq_checks = [(i, source.irq_pending, i != 3) for i, source in sources.items()]
    first = None
    start = perf_counter()
    for _ in range(iterations):
        if candidate:
            first = first_pending(intc)
        else:
            rows = intc.pending()
            first = rows[0] if rows else None
    elapsed = perf_counter() - start
    if first != 2 or any(source.count != iterations for source in sources.values()):
        raise RuntimeError('IRQ or source sampling changed')
    return elapsed


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--count', type=int, default=100000)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    if args.count < 1:
        parser.error('count must be positive')
    runs = []
    for order in ((False, True), (True, False), (False, True)):
        for candidate in order:
            runs.append({'candidate': candidate, 'elapsed_s': run(args.count, candidate)})
    medians = {str(value): median(r['elapsed_s'] for r in runs if r['candidate'] == value)
               for value in (False, True)}
    with open(args.out, 'x', encoding='utf-8') as out:
        json.dump({'scope': 'synthetic IRQ polling only; no guest or speed claim',
                   'count': args.count, 'runs': runs, 'median_s': medians}, out, indent=2)


if __name__ == '__main__':
    main()
