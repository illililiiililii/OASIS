from unittest import TestCase
from unittest.mock import Mock,call

from oasis92_preference import preferred,request
from test_cores92 import row

TABLE=row(0,0,0)+row(1,1,1)+row(2,1,1,1)+row(3,2,1)+row(4,3,0)


class Preference(TestCase):
    def test_whole_board(self):
        self.assertEqual(preferred(TABLE,31),(101,103))
        self.assertEqual(preferred(TABLE+row(5,5,1,2),63),(101,103))
        self.assertEqual(preferred(TABLE+row(5,5,1),63),(101,103,105))

    def test_unknown_or_constrained(self):
        for data,mask in ((TABLE[:-1],31),(TABLE,15),(TABLE[:96],7),(TABLE+row(4,3,0),31),
                          (TABLE+row(5,4,0,group=1),63),(row(0,0,1)+row(1,1,1),3),
                          (TABLE+row(5,1,0),63),(TABLE+row(5,4,0),31),(TABLE+b'x',31),
                          (TABLE+bytes(8),31),(TABLE[:-64]+row(3,2,1,2)+TABLE[-32:],31)):
            self.assertFalse(preferred(data,mask))

    def fake(self):
        obj=Mock()
        obj.masks.return_value=(31,31)
        obj.topology.return_value=TABLE
        obj.active=()
        obj.read.side_effect=lambda default=False: () if default else obj.active
        obj.set_ids.side_effect=lambda value: setattr(obj,'active',value)
        return obj

    def test_restore_only_own_assignment(self):
        a=self.fake()
        with self.assertRaises(ValueError),request(a) as ids:
            self.assertEqual(a.active,ids)
            raise ValueError('abort')
        self.assertEqual(a.active,())
        self.assertEqual(a.set_ids.call_args_list,[call((101,103)),call(())])
        with request(a):
            a.active=(799,)
        self.assertEqual(a.active,(799,))

    def test_user_choices(self):
        for field in ('default','selected','mask','changed'):
            a=self.fake()
            if field=='default':
                a.read.side_effect=lambda process=False: (5,) if process else ()
            elif field=='selected':
                a.active=(22,)
            elif field=='mask':
                a.masks.return_value=(15,31)
            else:
                a.masks.side_effect=[(31,31),(30,31)]
            with request(a) as selection:
                self.assertFalse(selection)
            a.set_ids.assert_not_called()
