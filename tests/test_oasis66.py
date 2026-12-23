import itertools
import json
import unittest

from oasis65_replay import EVIDENCE, schedule
from oasis66_ledger import ledger


class Replay66(unittest.TestCase):
    def test_original_order_no_wake(self):
        plan = schedule(False, "original66")
        self.assertEqual(
            [list(step) for step in plan],
            json.loads(EVIDENCE.read_text(encoding="utf8"))["tab64f"]["actions"],
        )
        self.assertEqual([op for _, op in plan[-3:]], ["rear", "clear", "end"])
        with self.assertRaises(ValueError):
            schedule(True, "original66")

    def test_settings_with_camera(self):
        plan = schedule(False, "chime66")
        self.assertTrue(all(a[0] < b[0] for a, b in itertools.pairwise(plan)))
        self.assertEqual(sum(op == "tap 615 244" for _, op in plan), 14)
        tail = [op for _, op in schedule(False, "idle65")[-12:]]
        tail[-5] = "tap 778 461"
        self.assertEqual([op for _, op in plan[-12:]], tail)

    def test_audition_is_offline_only(self):
        import sys
        from unittest.mock import patch

        import oasis47_phone
        import oasis66_audition

        with self.assertRaises(ValueError):
            oasis66_audition.trial(object, 100)
        with patch.object(sys, "argv", ["test", "--preview66", "test"]):
            for kw in [
                {},
                {"map65": 3},
                {"offline55": "test", "map65": 2},
                {"offline55": "test", "map65": 3, "controls": object()},
            ]:
                with self.assertRaisesRegex(ValueError, "offline chime"):
                    oasis47_phone.main(**kw)
        plan = schedule(False, "chime66")
        self.assertEqual(plan[18][1], "tap 690 223")
        self.assertEqual(plan[22][1], "tap 690 277")

    def test_credit_and_stop(self):
        rows = []

        def add(k, a=0, b=0, ch=4):
            i = len(rows)
            rows.append((i, i, k, ch, a, b, 1, 1))

        add(1, 0x8001)
        add(1, 1)
        add(2, 0x8004)
        add(1)
        add(74)
        add(78)
        add(88, 100, 0, 3)
        add(79, 0, 4096)
        add(11, 4096)
        add(84, 0, 1)
        add(89, 100, 81, 3)
        split = len(rows)
        add(2, 0x8004)
        add(87, 0, 1)
        add(1, 0x8002)
        add(85)
        add(86)
        self.assertEqual(ledger(rows)["grants"], 1)
        for bad in (
            rows[:-1],
            [r for r in rows if r[2] != 84],
            rows[:10] + rows[9:],
            rows[:split] + [(*rows[split][:2], 1, 4, 0x8002, 0, 1, 1)] + rows[split:],
            rows[:9] + rows[split : split + 1] + rows[9:],
            rows[:split] + rows[split + 1 :],
            rows[:split] + rows[split + 2 :],
        ):
            with self.assertRaises(ValueError):
                ledger(bad)
        del rows[split : split + 2]
        rows[-2] = (*rows[-2][:5], 1, 1, 1)
        self.assertEqual(ledger(rows)["resets"], [(1, True, [(1, 0)])])
        self.assertEqual(ledger(rows)["discarded_after_stop"], 1)
        del rows[-3]
        self.assertEqual(ledger(rows)["discarded_before_stop"], 1)
