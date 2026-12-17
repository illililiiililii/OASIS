import importlib.util
import unittest

from gd13my_mmio import OmapIntc


@unittest.skipUnless(importlib.util.find_spec('oasis_irq_native'), 'optional native extension not built')
class NativeIrq(unittest.TestCase):
    def compare(self, scenario):
        import oasis_irq_native
        outcomes = []
        for native in (False, True):
            log = []
            controller = OmapIntc({})
            scenario(controller, log)
            try:
                if native:
                    result = oasis_irq_native.first_pending(controller)
                else:
                    pending = controller.pending()
                    result = pending[0] if pending else None
                outcomes.append(('ok', result, log))
            except Exception as error:
                outcomes.append((type(error).__name__, str(error), log))
        self.assertEqual(outcomes[0], outcomes[1])

    def test_order_masked_and_multiple_pending(self):
        def setup(controller, log):
            def source(name, value):
                def sample():
                    log.append(name)
                    return value
                return sample
            controller._irq_checks = [(0, source('zero', True), True),
                                      (1, source('masked', True), False),
                                      (2, source('second', True), True)]
        self.compare(setup)

    def test_exception_and_mutation_match_original_iteration(self):
        def failing(controller, log):
            def fail():
                log.append('fail')
                raise RuntimeError('device failure')
            controller._irq_checks = [(2, lambda: True, True), (3, fail, True)]
        self.compare(failing)

        def mutating(controller, log):
            def mutate():
                log.append('mutate')
                controller._irq_checks.pop()
                return True
            def sampled():
                log.append('must-not-run')
                return True
            controller._irq_checks = [(1, mutate, True), (2, sampled, True)]
        self.compare(mutating)

    def test_uninitialized_controller_uses_original_initialization(self):
        import oasis_irq_native
        class Source:
            def irq_pending(self): return True
        controller = OmapIntc({5: Source()})
        controller.masks[0] &= ~(1 << 5)
        self.assertEqual(oasis_irq_native.first_pending(controller), 5)
        self.assertEqual(oasis_irq_native.first_pending(controller), 5)
