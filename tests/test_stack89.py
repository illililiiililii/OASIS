import unittest
from threading import get_ident
from time import monotonic,sleep
from unittest.mock import patch
from oasis89_stack import stack_at,Observer


class Stack(unittest.TestCase):
    def test_names(self):
        trace=stack_at(get_ident())
        self.assertEqual(trace[0],'oasis89_stack.py@stack_at')
        self.assertTrue(all('/' not in k and '\\' not in k for k in trace))
        with self.assertRaises(RuntimeError):stack_at(-1)

    def test_bound(self):
        obs=Observer()
        for i in range(6200):
            obs.add((str(i),)*22,i*1000000)
        self.assertEqual((len(obs.calls),obs.capped),(2049,4152))
        self.assertEqual(len(obs.gaps),201)
        with self.assertRaises(RuntimeError):obs.report()

    def test_exit(self):
        with Observer() as probe:
            end=monotonic()+1
            while probe.count<2 and monotonic()<end:sleep(.01)
        self.assertGreaterEqual(probe.report()['observations'],2)
        self.assertFalse(probe.worker.is_alive())
        with self.assertRaises(RuntimeError):probe.__enter__()

    def test_failure(self):
        with self.assertRaisesRegex(ValueError,'guest'):
            with Observer() as probe:
                raise ValueError('guest')
        self.assertFalse(probe.worker.is_alive())
        with patch('oasis89_stack.stack_at',side_effect=RuntimeError('no frame')):
            with self.assertRaisesRegex(RuntimeError,'invalid host'):
                with Observer() as probe:
                    probe.worker.join(1)
        with self.assertRaises(RuntimeError):probe.report()
