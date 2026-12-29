from contextlib import ExitStack
from struct import pack
from unittest import TestCase
from unittest.mock import Mock, patch

from oasis92_cores import Allocation, companion, efficient_mask


def row(cpu,core,rank,flags=0,group=0):
    return pack('<IIIH6B12x',32,0,100+cpu,group,cpu,core,0,0,rank,flags)


# Deliberately interleave the two classes. Never assume fixed processor IDs.
DATA = row(0,0,0)+row(1,1,1)+row(2,1,1)+row(3,2,0)


class Placement(TestCase):
    def test_select_only_whole_efficient_cores(self):
        self.assertEqual(efficient_mask(DATA,15),9)
        self.assertEqual(efficient_mask(DATA+row(4,4,0,1),31),9)
        self.assertEqual(efficient_mask(DATA+row(4,4,0,2),31),9)
        self.assertEqual(efficient_mask(DATA+row(4,4,0),31),25)

    def test_reject_malformed_or_limited_layouts(self):
        for data,mask in ((DATA[:32],1),(DATA,14),(DATA+row(1,2,1),15),(DATA[:-1],15),
                          (DATA+row(4,3,0,group=1),31),(DATA+b'x',15),(DATA+bytes(8),15),
                          (DATA[:96],7),(row(0,0,1)+row(1,1,1),3),(DATA+row(4,2,0,2),31)):
            self.assertEqual(efficient_mask(data,mask),0)

    def test_secondary_and_release(self):
        with patch('oasis92_cores.occupied') as busy, patch('oasis92_cores.CurrentDesktop') as create:
            report = Mock()
            with ExitStack() as stack:
                busy.return_value = False
                self.assertIsNone(companion(stack,None,report))
                create.assert_not_called()
                busy.return_value = True
                desktop = create.return_value
                desktop.topology.return_value = DATA
                desktop.masks.side_effect = [(15,15),(15,15),(9,15)]
                release = companion(stack,None,report)
                desktop.apply.assert_called_once_with(9)
                release()
            self.assertEqual([c.args[0] for c in desktop.apply.call_args_list],[9,15])

    def test_keep_external_changes(self):
        d = Mock()
        d.topology.return_value = DATA
        d.masks.side_effect = [(7,15),(15,15),(15,15),(3,15)]
        lease = Allocation(d)
        self.assertFalse(lease.take())
        self.assertTrue(lease.take())
        lease.restore()
        d.apply.assert_called_once_with(9)

    def test_no_restriction_when_unsupported(self):
        with patch('oasis92_cores.occupied',return_value=True), \
             patch('oasis92_cores.CurrentDesktop',side_effect=AttributeError):
            with ExitStack() as stack:
                self.assertIsNone(companion(stack,None,Mock()))
