import unittest
from oasis80_composition import foreground, BASELINE


class Foreground(unittest.TestCase):
    def test_full_key_cannot_pass_on_valid_number(self):
        normal = dict(event='camera75', keys=360777, number=0, key=0xf818, base=BASELINE)
        foreground([normal])
        for change in [dict(keys=384000), dict(base='different'), dict(key=0), dict(keys=1)]:
            with self.assertRaisesRegex(ValueError, 'not preserved'):
                foreground([normal, dict(normal, **change), normal])

    def test_no_positive_sample(self):
        with self.assertRaises(ValueError):
            foreground([dict(event='camera75', number=None)])
