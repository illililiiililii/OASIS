from unittest import TestCase
from check92_whole import collect,region


class Whole(TestCase):
    def test_innermost(self):
        s=['machine','WindowedRun.run_window','Uc.emu_start','uccallback.outer','KernelRun.service_block']
        self.assertEqual(region(s),'clock')
        self.assertEqual(region(s+['KernelRun.poll_irq','OmapIntc.pending']),'irq')
        self.assertEqual(region(s+['WindowedRun.poll_devices','LcdDisplay.capture_rgb','SnapshotReader.capture']),'lcd')
        self.assertEqual(region(s[:-2]),'engine')

    def test_disjoint(self):
        trace=('tid:91;uc.py:Uc.emu_start:33 100\n'
               'tid:91;uc.py:Uc.emu_start:33;guest.py:GuestExceptions.interrupt:421 20\n'
               'tid:91;uc.py:Uc.emu_start:33;guest.py:GuestExceptions.interrupt:42 3\n')
        counts=collect(trace,136)
        self.assertEqual(counts,{'engine':100,'exception':23})
        self.assertEqual(counts.total(),123)
        for bad in ('',trace+'tid:92;a:b:2 1',trace+'tid:91;a:b:2 0',trace*2,trace+'unknown 1'):
            with self.assertRaises(ValueError):
                collect(bad,136)
