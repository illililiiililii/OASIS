import unittest

from oasis_mmc_read_trace import ReadTrace
from oasis_mmc_trace_summary import summarize


class MmcReadTrace(unittest.TestCase):
    def test_tail_and_bounded_records_preserve_original_entries(self):
        trace = ReadTrace(lambda: 123, cap=2, now=lambda: 4.5)
        for index in range(40):
            trace.append((100 + index, 1))
        self.assertEqual(list(trace), [(100 + index, 1) for index in range(8, 40)])
        self.assertEqual(trace.dropped, 38)
        self.assertEqual(trace.errors, 0)
        self.assertEqual(trace.records[0], {'lba': 100, 'sectors': 1, 'ticks': 123, 'host_monotonic': 4.5})

    def test_observation_error_does_not_drop_original_entry(self):
        def fail():
            raise RuntimeError('clock unavailable')
        trace = ReadTrace(fail)
        trace.append((123, 8))
        self.assertEqual(list(trace), [(123, 8)])
        self.assertEqual(trace.errors, 1)
        self.assertEqual(trace.records, [])

    def test_partition_summary_splits_boundary_and_rejects_truncation(self):
        trace = {'scope': 'fixture', 'first_lba': 1000, 'errors': 0, 'dropped': 0,
                 'partitions': {'mbr_sha256': 'test', 'entries': [
                     {'index': 1, 'start': 10, 'sectors': 10},
                     {'index': 2, 'start': 20, 'sectors': 10}]},
                 'records': [{'lba': 1018, 'sectors': 5, 'ticks': 2}]}
        events = [{'event': 'mmc-read-trace', 'data': trace}]
        for event, tick in [('navi-step1-start', 1), ('navi-step1-end', 3),
                            ('navi-init-map-start', 3), ('navi-init-map-section-end', 4)]:
            events.append({'event': event, 'ticks': tick})
        doc = {'events': events}
        group = summarize(doc)['groups']['navi-step1-start..navi-step1-end']
        self.assertEqual(group['requests'], 1)
        self.assertEqual(group['sector_count'], {'partition-1': 2, 'partition-2': 3})
        trace['dropped'] = 1
        with self.assertRaisesRegex(ValueError, 'incomplete'):
            summarize(doc)

    def test_fat_sector_run_and_elapsed_span(self):
        trace = {'scope': 'fixture', 'first_lba': 1000, 'errors': 0, 'dropped': 0,
                 'partitions': {'mbr_sha256': 'test', 'entries': [
                     {'index': 1, 'start': 10, 'sectors': 100}]},
                 'records': [{'lba': 1015 + i, 'sectors': 1, 'ticks': i + 2,
                              'host_monotonic': i * 0.25} for i in range(3)]}
        events = [{'event': 'mmc-read-trace', 'data': trace}]
        for event, tick in [('navi-step1-start', 1), ('navi-step1-end', 6),
                            ('navi-init-map-start', 6), ('navi-init-map-section-end', 7)]:
            events.append({'event': event, 'ticks': tick})
        geo = [{'index': 1, 'start': 10, 'reserved': 5, 'fats': 1, 'fat_sectors_each': 10}]
        group = summarize({'events': events}, geo)['groups']['navi-step1-start..navi-step1-end']
        run = group['fat_single_sector_runs']['partition-1-fat']
        self.assertEqual(group['fat_sectors'], {'partition-1-fat': 3})
        self.assertEqual((run['longest_filtered_lba_run_requests'], run['host_span_s'],
                          run['guest_tick_span']), (3, 0.5, 2))
        self.assertEqual(run['interleaved_other_requests'], 0)
        trace['records'].insert(1, {'lba': 1050, 'sectors': 1, 'ticks': 2,
                                   'host_monotonic': 0.125})
        group = summarize({'events': events}, geo)['groups']['navi-step1-start..navi-step1-end']
        self.assertEqual(group['fat_single_sector_runs']['partition-1-fat']['interleaved_other_requests'], 1)
