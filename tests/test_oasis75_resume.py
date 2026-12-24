"""PC marker replay. No codec, playback, hardware or phone is required."""
from collections import Counter
from types import SimpleNamespace
import unittest

from oasis64_stages import Stages, ROW
from oasis66_ledger import ledger


class Resume75(unittest.TestCase):
    def sample(self, drop=None, delay=0, pay=True):
        tick = 0
        monitor = SimpleNamespace(clock=lambda: tick, stats=Counter(), note=lambda *a: None)
        capture = Stages(monitor)
        def add(k, a=0, b=0, ch=4):
            nonlocal tick
            tick += delay if k == 13 else 1
            if (k, ch, a) != drop:
                monitor.note(k, ch, a, b)
            monitor.stats["music_data"] += int((k, ch, a) == (1, 4, 0))

        def job():
            add(74, 0, 1382)
            add(78)
            add(79, 0, 4096)
            add(11, 4096)

        def ack():
            add(2, 0x8004)
            add(87, 0, 1)

        add(1, 0x8001)
        add(1, 1)
        add(2, 0x8004)
        add(1, 0, 1382)
        job()
        ack()
        add(85)
        add(86)
        add(2, 19, 5, 0)
        add(1, 0, 1382)
        add(2, 19, 6, 0)
        add(98, 3)
        add(2, 11, 0, 0)
        add(1, 12, 0, 0)
        add(99, 4)
        add(1, 0, 1382)
        add(13, 1)
        job()
        if pay:
            ack()
        add(1, 0x8002)
        add(85, 0, int(not pay))
        add(86)
        return list(ROW.iter_unpack(capture.data[:capture.used]))

    def test_rejoin_preserves_revoked_data_and_needs_actual_grant(self):
        rows = self.sample()
        with self.assertRaises(ValueError):
            ledger(rows)
        r = ledger(rows, rejoin=True)
        self.assertEqual((r['without_job'], r['resumed_jobs'], r['grants']), (1, [3], 2))
        self.assertEqual(r['counts']['resumed_grants'], 1)
        stopped = ledger(self.sample(pay=False), rejoin=True)
        self.assertNotIn('resumed_grants', stopped['counts'])
        self.assertEqual(stopped['discarded_after_stop'], 1)

    def test_wrong_epoch_stale_reset_and_false_success(self):
        rows = self.sample()
        for mark, change in [
            ((1, 0, 12), (1, 4, 0x8002)),
            ((1, 0, 12), (1, 4, 0x8001)),
            ((2, 0, 19, 6), (3, 0, 19)),
            ((86, 4), (86, 4, 0, 0, 3)),
            ((13, 4), (13, 4, 1, 0, 2)),
        ]:
            bad = list(rows)
            i = next(i for i, r in enumerate(rows) if r[2:2+len(mark)] == mark)
            bad[i] = (*rows[i][:2], *change, *rows[i][2+len(change):])
            with self.subTest(change=change), self.assertRaises(ValueError):
                ledger(bad, rejoin=True)

    def test_no_inference_from_focus_or_elapsed_time(self):
        for marker in [(2, 0, 19), (98, 4, 3), (2, 0, 11), (1, 0, 12),
                       (99, 4, 4), (13, 4, 1)]:
            with self.subTest(marker=marker), self.assertRaises(ValueError):
                ledger(self.sample(drop=marker), rejoin=True)
        with self.assertRaises(ValueError):
            ledger(self.sample(delay=3*32768), rejoin=True)
