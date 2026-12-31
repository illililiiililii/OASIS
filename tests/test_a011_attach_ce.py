from unittest import TestCase
from unittest.mock import patch
from check_a011_attach_ce import Attach,TAG,Controls,main,R13
from check_a011_aa_rear import Rear,TAG as rear
from check89_clockarm import compare_site
from check_a011_wave_boundary import Boundary
import check_a011_controls as panel


class Trial(TestCase):
    def test_only_new_ram_pair(self):
        args=dict(home=True,renderer=64,route170=True,worker194=True,menu_a011=True)
        for tag,guest in [(TAG,Rear),(TAG,Controls),(rear,Attach),(TAG+'1',Attach)]:
            with self.assertRaises(ValueError):main(tag,'retire','stages',guest=guest,**args)
        with patch.object(panel,'receipts',side_effect=RuntimeError('selected')) as probe:
            with self.assertRaisesRegex(RuntimeError,'selected'):
                main(TAG,'retire','stages',guest=Attach,**args)
            probe.assert_called_once_with(R13)

    def test_no_other_anchors(self):
        with self.assertRaises(ValueError):compare_site(None,worker194=True,attach=True)
        with self.assertRaises(ValueError):Boundary(None,None,attach=True)
        with self.assertRaises(ValueError):panel.overlay(None,None,None,None,None,attach=True)
