from io import BytesIO
import tempfile
import unittest

from gd13my_mmio import ReadOnlyHsMmc
from oasis_mmc_host_io_trace import HostIoTrace
from oasis_mmc_host_io_summary import summarize


class HostIoObservation(unittest.TestCase):
    def test_bytes_short_read_seek_and_backing_are_unmodified(self):
        backing = BytesIO(b'abc')
        trace = HostIoTrace(backing)
        self.assertEqual(trace.seek(1), 1)
        self.assertEqual(trace.read(4), b'bc')
        self.assertEqual(backing.getvalue(), b'abc')
        self.assertEqual(trace.report()['records'][1]['returned_bytes'], 2)
        self.assertEqual(trace.report()['records'][1]['requested_bytes'], 4)

    def test_error_propagates_and_capacity_does_not_change_reads(self):
        backing = BytesIO(b'a')
        trace = HostIoTrace(backing, capacity=1)
        with self.assertRaises(ValueError):
            trace.seek(-1)
        self.assertFalse(trace.report()['records'][0]['success'])
        self.assertEqual(trace.read(1), b'a')
        self.assertEqual(trace.report()['dropped'], 1)

    def test_observation_error_does_not_replace_io_result(self):
        calls = iter((1, 1, 2))
        trace = HostIoTrace(BytesIO(b'a'), wall=lambda: next(calls), cpu=lambda: next(calls))
        self.assertEqual(trace.read(1), b'a')
        self.assertEqual(trace.report()['observation_errors'], 1)

    def test_mmc_read_and_short_backing_behavior_are_unchanged(self):
        with tempfile.TemporaryFile() as backing:
            backing.write(bytes(range(256)) * 2)
            backing.flush()
            mmc = ReadOnlyHsMmc(backing)
            trace = HostIoTrace(backing)
            mmc.image = trace
            mmc.state = 4
            mmc.write(0x104, 4, 512)
            mmc.command(17, 0, 1 << 21)
            self.assertEqual(mmc.payload, bytes(range(256)) * 2)
            self.assertEqual([r['operation'] for r in trace.records], ['seek', 'read'])
            backing.truncate(100)
            mmc.command(17, 0, 1 << 21)
            self.assertEqual(mmc.payload, b'')
            self.assertEqual(mmc.first_backing_error[3:], ('short', 100))
            self.assertEqual(trace.records[-1]['returned_bytes'], 100)

    def test_summary_requires_complete_matching_scope_and_excludes_crossing(self):
        clean = {'errors': 0, 'dropped': 0, 'unmatched': 0, 'pending': 0, 'halted': False}
        target = {'first_cluster': 2, 'target_fsd_read_scope': True, 'owner_id': 1,
                  'host_start': 1.0, 'host_end': 2.0}
        read = {'owner_id': 1, 'host_start': .5, 'host_end': 2.5}
        call = {'operation': 'read', 'start_ns': 1200000000, 'end_ns': 1300000000,
                'thread_cpu_ns': 20000000, 'success': True, 'returned_bytes': 512}
        crossing = dict(call, start_ns=900000000, end_ns=1100000000)
        events = [{'event': 'fat-extent-trace', 'data': dict(clean, records=[target])},
                  {'event': 'fat-read-trace', 'data': dict(clean, records=[read])},
                  {'event': 'mmc-host-io-trace', 'data': {'dropped': 0, 'observation_errors': 0,
                                                          'records': [call, crossing]}}]
        result = summarize({'events': events}, 2)
        self.assertEqual(result['crossing_calls_excluded'], 1)
        self.assertEqual(result['calls']['read']['returned_bytes'], 512)
        self.assertAlmostEqual(result['calls']['read']['wall_s'], .1)
        events[0]['data']['dropped'] = 1
        with self.assertRaises(ValueError):
            summarize({'events': events}, 2)
