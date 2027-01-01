"""No images, drive I/O, USB session or credentials required."""
import unittest
from pathlib import Path

from check_a011_cold_settle import expected_inputs
from oasis_a011_release import expected_chains, require_chains, require_side93, SIDE93
from check_oasis93_stage import RUN, BACK, receipt
from check_oasis93_side import TARGET, OWN, SIDE, CURRENT, PREVIOUS, media_path


class RetainMedia(unittest.TestCase):
    def test_explicit_seventh_member(self):
        six = {p:{'clusters':v} for p,v in expected_chains('A011-R14').items()}
        seven = six|{SIDE:{'clusters':33498}}
        self.assertEqual(set(seven),OWN)
        self.assertEqual(sum(v['clusters'] for v in seven.values()),receipt()['owned_clusters'])
        self.assertEqual(SIDE93,SIDE)
        self.assertEqual(CURRENT.lower(),'/diska'+SIDE)
        self.assertEqual(PREVIOUS.lower(),'/diska'+TARGET)
        self.assertNotIn(TARGET,OWN)
        self.assertEqual(BACK.name,receipt()['rollback'])
        require_chains('A011-R14',six)
        require_side93(seven)
        with self.assertRaises(ValueError):
            require_chains('A011-R14',seven)
        for p in seven:
            copy = seven.copy()
            copy.pop(p)
            with self.assertRaises(ValueError):
                require_side93(copy)
            for bad in [0,True,seven[p]['clusters']-1,seven[p]['clusters']+1]:
                with self.assertRaises(ValueError):
                    require_side93(copy|{p:{'clusters':bad}})
        with self.assertRaises(ValueError):
            require_side93(six|{TARGET:seven[SIDE]})

    def test_fixed_cycle(self):
        self.assertEqual(expected_inputs(RUN,'candidate'),3)
        self.assertEqual(expected_inputs(RUN,'rollback'),6)
        for path,kind in [(RUN,'factory89'),(Path('other')/RUN.name,'candidate'),
                          (RUN.with_name('A011-R15-base-cycle1'),'candidate')]:
            with self.assertRaises(ValueError):
                expected_inputs(path,kind)

    def test_only_frozen_r14(self):
        with self.assertRaises(AssertionError):
            media_path(PREVIOUS.encode('utf-16le')+bytes(2))
