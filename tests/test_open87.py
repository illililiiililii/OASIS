"""PC ADTS: time and ownership can change inside a successful decoder open."""
import unittest

import test_resume61 as r

COMMON=('-DOASIS_PEER70','-DOASIS_LATE71','-DTEST_LATE71')


@unittest.skipUnless(r.arm.CC.is_file(),'local CE ARM compiler required')
class Open87(unittest.TestCase):
    def test_race(self):
        for case in range(1,10):
            with self.subTest(case=case):
                r.arm.AudioPreemption.run_arm(self,'ce_resume61.c','-DCASE61=1','-DOASIS_RESUME61',
                    *COMMON,f'-DTEST_OPEN87={case}','-DOASIS_OPEN87')

    def test_pcm(self):
        for sat84 in (False, True):
            for case in (1,2):
                with self.subTest(case=case, sat84=sat84):
                    r.Resume61.run_lc(self,*COMMON,f'-DTEST_OPEN87={case}','-DOASIS_OPEN87',sat84=sat84)
