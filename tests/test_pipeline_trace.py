import importlib.util
from pathlib import Path
import unittest

PATH = Path(__file__).resolve().parents[1] / 'docs/research/aa-pipeline-profiling/parse_trace.py'
SPEC = importlib.util.spec_from_file_location('pipeline_trace_parser', PATH)
trace = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(trace)


class PipelineTraceTest(unittest.TestCase):
    def test_wrapped_tick_and_missing_boundaries(self):
        rows, dropped = trace.parse('900 trace_assembly_begin 7 4294967294\n'
                                    '901 trace_assembly_end 7 3\n'
                                    '902 trace_dropped 0 2\n')
        self.assertEqual(dropped, 0)
        self.assertEqual(trace.elapsed(rows[7], 'assembly_begin', 'assembly_end'), 5)
        self.assertIsNone(trace.elapsed(rows[7], 'push_begin', 'push_end'))

    def test_dropped_and_duplicate_are_not_silently_hidden(self):
        rows, dropped = trace.parse('1 trace_push_begin 1 10\n2 trace_dropped 3 1\n')
        self.assertEqual(dropped, 3)
        self.assertIn(1, rows)
        with self.assertRaises(ValueError):
            trace.parse('1 trace_push_begin 1 10\n2 trace_push_begin 1 11\n3 trace_dropped 0 2\n')
        with self.assertRaises(ValueError):
            trace.parse('1 trace_push_begin 1 10\n')
        with self.assertRaises(ValueError):
            trace.elapsed({'a': 10, 'b': 9}, 'a', 'b')


if __name__ == '__main__':
    unittest.main()
