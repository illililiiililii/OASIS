from random import Random
from unittest import TestCase

from check93_events import EmptyLines
from gd13my_mmio import RegisterBank
from test_sources92 import board,randomize


class Sources93(TestCase):
    def test_clocked_and_board_events(self):
        rng=Random(93)
        for shadow in True,False:
            with board() as base,board() as candidate:
                lines=EmptyLines(candidate,shadow)
                clock=[0xffffff00]
                for ctl in base,candidate:
                    timer=ctl.sources[37]
                    timer.clock=lambda:clock[0]
                    timer.write(0x24,4,0x41)
                    timer.write(0x1c,4,1)
                for n in range(400):
                    seed=rng.getrandbits(32)
                    lines.empty=None
                    for ctl in base,candidate:
                        if not n%73:
                            ctl.write(0x10,4,2)
                        randomize(ctl,Random(seed))
                        for bank in range(3):
                            ctl.write(0x84+bank*32,4,seed if n%2 else 0xffffffff)
                        timer=ctl.sources[37]
                        timer.write(0x38,4,(timer.counter()+7)&0xffffffff)
                        timer.write(0x18,4,1)
                    for _ in range(18):
                        clock[0]+=rng.randint(1,4)
                        self.assertEqual(base.pending(),lines.pending())
                        self.assertEqual(base.sources[37].data,candidate.sources[37].data)
                        self.assertEqual(base.sources[37].previous,candidate.sources[37].previous)
                self.assertGreater(lines.hits,1500)
                self.assertEqual(lines.changed,0)

    def test_unreported_new_source_fails_shadow(self):
        with board() as ctl:
            lines=EmptyLines(ctl,True)
            self.assertEqual(lines.pending(),[])
            spi=ctl.sources[65]
            for offset in 0x18,0x1c:
                RegisterBank.write(spi,offset,4,1)
            with self.assertRaisesRegex(AssertionError,'owner notification'):
                lines.pending()

    def test_mask_change_and_nested_notification(self):
        with board() as ctl:
            lines=EmptyLines(ctl,False)
            self.assertEqual(lines.pending(),[])
            ctl.write(0x84+64,4,2)
            spi=ctl.sources[65]
            for offset in 0x18,0x1c:
                RegisterBank.write(spi,offset,4,1)
            self.assertEqual(lines.pending(),[])
            ctl.write(0x88+64,4,2)
            self.assertEqual(lines.pending(),[65])
            lines.inside=1
            self.assertEqual(lines.pending(),[65])
            self.assertIsNone(lines.empty)
