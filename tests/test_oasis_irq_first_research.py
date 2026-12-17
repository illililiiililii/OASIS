import unittest

from gd13my_mmio import OmapIntc
from oasis_irq_first_research import first_pending


class Source:
    def __init__(self, name, values, log):
        self.name, self.values, self.log = name, iter(values), log

    def irq_pending(self):
        self.log.append(self.name)
        return next(self.values)


class FirstIrqResearch(unittest.TestCase):
    def check_equivalent(self, values, routes):
        logs, results = [], []
        for experiment in (False, True):
            log = []
            sources = {i: Source(i, states, log) for i, states in values.items()}
            controller = OmapIntc(sources)
            controller._irq_checks = [(i, sources[i].irq_pending, routes[i]) for i in sources]
            calls = []
            for _ in range(3):
                if experiment:
                    calls.append(first_pending(controller))
                else:
                    pending = controller.pending()
                    calls.append(pending[0] if pending else None)
            logs.append(log)
            results.append(calls)
        self.assertEqual(logs[0], logs[1])
        self.assertEqual(results[0], results[1])

    def test_order_zero_irq_multiple_sources_and_masked_sampling(self):
        self.check_equivalent({0: [True, False, False], 1: [True, True, False],
                               2: [True, True, True], 3: [False, False, False]},
                              {0: True, 1: True, 2: False, 3: True})

    def test_invalidated_cache_is_initialized_by_original_path(self):
        log = []
        controller = OmapIntc({5: Source(5, [True, True], log)})
        controller.masks[0] &= ~(1 << 5)
        self.assertIsNone(controller._irq_checks)
        self.assertEqual(first_pending(controller), 5)
        self.assertEqual(first_pending(controller), 5)
        self.assertEqual(log, [5, 5])
