import unittest

from oasis68_planes import classify, lines


class Plane(unittest.TestCase):
    def test_row_proof(self):
        prior = bytes(1152000)
        final = b"x" * 1152000
        mix = prior[: 2400 * 100] + b"y" * 2400 + final[2400 * 101 :]
        self.assertEqual(
            classify(lines(prior), lines(mix), lines(final)),
            {"shared": 0, "old": 25, "new": 379, "other": 1},
        )
        self.assertTrue(classify((), (), ())["unavailable"])

    def test_final_without_another_video_ack(self):
        from types import SimpleNamespace
        from unittest.mock import Mock

        from oasis68_planes import finish

        old = lines(bytes(1152000))
        trial = SimpleNamespace(
            rows68=old, pending68=[(13, old)], unresolved57=2, record=Mock()
        )
        for _ in range(2):
            finish(trial, b"x" * 1152000)
        trial.record.assert_called_once_with(
            "row-comparison68", seq=13, shared=0, old=405, new=0, other=0
        )
        self.assertEqual(trial.unresolved57, 2)
