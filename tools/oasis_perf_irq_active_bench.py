"""Research-only early active IRQ guard; no guest, hardware, or runtime patch."""
import json
import statistics
import time
from types import SimpleNamespace

from emulate_gd13my import KernelRun


class Cpu:
    def __init__(self):
        self.reads = 0

    def reg_read(self, _):
        self.reads += 1
        return 0


class Intc:
    def __init__(self, active):
        self.active = active
        self.checks = 0

    def pending(self):
        self.checks += 1
        return []


def candidate(run, cpu):
    intc = run.irq_controller
    if intc is None or run.clock_units < run.irq_poll_at:
        return
    if intc.active is not None:
        run.irq_poll_at = run.clock_units + 1024
        return
    KernelRun.poll_irq(run, cpu, 0x1000)


def trial(active, use_candidate, count):
    cpu = Cpu()
    intc = Intc(active)
    run = SimpleNamespace(irq_controller=intc, clock_units=1024, irq_poll_at=0)
    start = time.perf_counter()
    for _ in range(count):
        run.irq_poll_at = 0
        if use_candidate:
            candidate(run, cpu)
        else:
            KernelRun.poll_irq(run, cpu, 0x1000)
    return {'wall_s': time.perf_counter() - start, 'reads': cpu.reads,
            'pending_checks': intc.checks, 'next_poll': run.irq_poll_at, 'active': intc.active}


def main():
    runs = []
    for active in (None, 7):
        pairs = []
        for _ in range(3):
            before, after = trial(active, False, 100000), trial(active, True, 100000)
            if any(before[key] != after[key] for key in ('pending_checks', 'next_poll', 'active')):
                raise AssertionError('observable state differs')
            pairs.append({'baseline': before, 'candidate': after})
        runs.append({'active': active, 'runs': pairs,
                     'median_baseline_s': statistics.median(p['baseline']['wall_s'] for p in pairs),
                     'median_candidate_s': statistics.median(p['candidate']['wall_s'] for p in pairs)})
    print(json.dumps({'scope': 'fake CPU/intc, no guest; no interrupt delivery or register-read errors',
                      'calls_per_trial': 100000, 'results': runs}, indent=2))


if __name__ == '__main__':
    main()
