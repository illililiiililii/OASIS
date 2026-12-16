"""Isolated IRQ candidate; no emulated guest, device, or OASIS runtime changes."""
import json
import statistics
import time

from gd13my_mmio import GpTimer, OmapIntc


def first_pending_candidate(intc):
    checks = intc._irq_checks
    if checks is not None and len(checks) == 1:
        irq, pending, routed = checks[0]
        return irq if pending() and routed else None
    pending = intc.pending()
    return pending[0] if pending else None


def first_pending_baseline(intc):
    pending = intc.pending()
    return pending[0] if pending else None


class Source:
    def __init__(self, number, active, calls):
        self.number, self.active, self.calls = number, active, calls

    def irq_pending(self):
        self.calls.append(self.number)
        return self.active


class QuietSource:
    def irq_pending(self):
        return False


def exercise(values, routed, warmed, candidate):
    calls = []
    intc = OmapIntc({i: Source(i, value, calls) for i, value in enumerate(values)})
    intc.routes_irq = lambda irq: routed[irq]
    if warmed:
        intc.pending()
        calls.clear()
    if candidate:
        result = first_pending_candidate(intc)
    else:
        pending = intc.pending()
        result = pending[0] if pending else None
    return result, calls


def timer_latch(candidate):
    tick = [0]
    timer = GpTimer(lambda: tick[0])
    intc = OmapIntc({37: timer})
    timer.write(0x1c, 4, 1)
    timer.write(0x38, 4, 5)
    timer.write(0x24, 4, 0x41)
    intc.pending()  # Warm the masked timer check.
    tick[0] = 8
    result = first_pending_candidate(intc) if candidate else (intc.pending() or [None])[0]
    return result, timer.previous, timer.read(0x18, 4)


def main():
    checked = 0
    for values in ((), (False,), (True,), (True, False), (True, True), (False, True, True)):
        for mask in range(1 << len(values)):
            routed = tuple(bool(mask & (1 << i)) for i in range(len(values)))
            for warmed in (False, True):
                if exercise(values, routed, warmed, False) != exercise(values, routed, warmed, True):
                    raise AssertionError((values, routed, warmed))
                checked += 1
    if timer_latch(False) != timer_latch(True):
        raise AssertionError('masked timer latch changed')
    intc = OmapIntc({37: QuietSource()})
    intc.routes_irq = lambda _: True
    intc.pending()
    runs = []
    for _ in range(3):
        row = {}
        for label, fn in (('baseline', lambda: first_pending_baseline(intc)),
                          ('candidate', lambda: first_pending_candidate(intc))):
            start = time.perf_counter()
            for _ in range(100000):
                fn()
            row[label + '_s'] = time.perf_counter() - start
        runs.append(row)
    print(json.dumps({'scope': 'synthetic OMAP interrupt sources; no guest', 'cases': checked,
                      'masked_timer_latch': timer_latch(True), 'calls_per_trial': 100000, 'runs': runs,
                      'baseline_median_s': statistics.median(x['baseline_s'] for x in runs),
                      'candidate_median_s': statistics.median(x['candidate_s'] for x in runs)}, indent=2))


if __name__ == '__main__':
    main()
