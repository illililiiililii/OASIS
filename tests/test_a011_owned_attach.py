from unittest import TestCase
from unittest.mock import patch
from check188_worker import EnrolledUsb,_build
import oasis_a011_receiver as kit


class AttachmentScope(TestCase):
    def test_require_correct_predecessor(self):
        def read(name):return (kit.ROOT/'src/ce'/name).read_bytes()
        v=kit.version_event_guard(b'#define OASIS_VERSION_RETURN 1\n'+read(kit.CLIENT),read(kit.VERSION_EVENT))
        s=kit.switch_event_guard(v,read(kit.SWITCH_EVENT))
        d=kit.drain_guard(s,read(kit.DRAIN_EVENT))
        for wrong in (v,s,d+b' '):
            with self.assertRaises(ValueError):kit.owned_guard(wrong)
        self.assertFalse(d.startswith(b'#define OASIS_SINGLE_ATTACH27'))
        r=kit.owned_guard(d)
        self.assertEqual(kit.digest(r),kit.OWNED_ATTACH)
        self.assertTrue(r.startswith(b'#define OASIS_SINGLE_ATTACH27 1\n'))
        self.assertLess(r.index(b'CE_HANDLE owner ='),r.index(b'!prior_result_consumed(&link)'))
        self.assertLess(r.index(b'!prior_result_consumed(&link)'),r.index(b'link.out_pending = session_event'))
        self.assertLess(r.index(b'int success = negotiate('),r.rindex(b'CloseHandle(owner)'))
        with self.assertRaisesRegex(ValueError,'owner requires drain'):
            _build({},True,True,True,True,False,None,owned=True)

    def test_owner_model_is_opt_in_and_balanced(self):
        c=object.__new__(EnrolledUsb)
        c.events={}
        c.text=lambda _:c.owner_name
        with self.assertRaises(ValueError):c.CreateEventW(0,1,0,1)
        with patch.object(EnrolledUsb,'owner_fixture',True):
            self.assertEqual(c.CreateEventW(0,1,0,1),250)
            self.assertEqual(c.event_error,0)
            self.assertEqual(c.CreateEventW(0,1,0,1),250)
            self.assertEqual(c.event_error,183)
            for _ in range(2):self.assertEqual(c.CloseHandle(250),1)
            with self.assertRaises(AssertionError):c.CloseHandle(250)
        self.assertFalse(c.owner_fixture)
        self.assertEqual(c.owner_handles,0)
