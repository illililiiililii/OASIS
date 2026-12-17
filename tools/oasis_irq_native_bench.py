"""Three-way synthetic IRQ dispatch benchmark with source-call verification."""
import argparse
import json
from pathlib import Path
from statistics import median
from time import perf_counter
from gd13my_mmio import OmapIntc
from oasis_irq_first_research import first_pending
import oasis_irq_native


class Source:
    def __init__(self, active): self.active, self.calls = active, 0
    def irq_pending(self):
        self.calls += 1
        return self.active


def run(mode, count):
    sources = [Source(i == 2) for i in range(6)]
    intc = OmapIntc(dict(enumerate(sources)))
    intc._irq_checks = [(i, source.irq_pending, i != 3) for i, source in enumerate(sources)]
    selected = None
    start = perf_counter()
    for _ in range(count):
        if mode == 'native':
            selected = oasis_irq_native.first_pending(intc)
        elif mode == 'python':
            selected = first_pending(intc)
        else:
            pending = intc.pending()
            selected = pending[0] if pending else None
    elapsed = perf_counter() - start
    if selected != 2 or any(s.calls != count for s in sources):
        raise ValueError('source call count or selected IRQ differs')
    return elapsed


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--count', type=int, default=100000)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.count < 1:
        parser.error('count must be positive')
    rows = []
    for order in (('original', 'python', 'native'), ('native', 'python', 'original'),
                  ('python', 'original', 'native')):
        for mode in order:
            rows.append({'mode': mode, 'elapsed_s': run(mode, args.count)})
    medians = {name: median(row['elapsed_s'] for row in rows if row['mode'] == name)
               for name in ('original', 'python', 'native')}
    with args.out.open('x', encoding='utf-8') as out:
        json.dump({'scope': 'synthetic Python IRQ source loop; no guest speed claim',
                   'calls_per_run': args.count, 'runs': rows, 'median_s': medians}, out, indent=2)


if __name__ == '__main__':
    main()
