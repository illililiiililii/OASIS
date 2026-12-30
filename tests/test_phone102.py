"""Two approved physical ports, one enrolled phone. No real device access."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

import oasis92_relink as r
import test_relink92 as sim


class EnrolledPhone(TestCase):
    def test_select_only_one_and_verify_before_return(self):
        for port in ('1-1','1-2'):
            for kind in (r.NORMAL,r.ACCESSORY):
                d=sim.phone(kind,port=port)
                inventory=Mock(return_value=[d])
                with patch.object(r,'identity102') as verify:
                    self.assertEqual(r.approved102(inventory),d)
                    verify.assert_called_once_with(d)
                    self.assertEqual(inventory.call_count,2)

    def test_ambiguous_unapproved_storage_or_moved(self):
        d=sim.phone(port='1-2')
        with patch.object(r,'identity102') as verify:
            for rows in ([],[d,sim.phone()],[sim.phone(port='1-3')],[sim.phone(storage=True)]):
                with self.assertRaises(r.Blocked):
                    r.approved102(lambda:rows)
            with self.assertRaises(r.Blocked):
                r.approved102(lambda:[d],port='1-1')
            verify.assert_not_called()
            for changed in (sim.phone(),sim.phone(port='1-2',address=5),sim.phone(r.NORMAL,port='1-2')):
                with self.assertRaises(r.Blocked):
                    r.approved102(Mock(side_effect=[[d],[changed]]))

    def test_enrollment_required_and_bound_to_mode(self):
        with TemporaryDirectory() as folder, patch.object(r,'PHONE_PIN',Path(folder).resolve()/'phone'), patch.object(r,'call') as query:
            with self.assertRaises(r.Blocked):
                r.identity102(sim.phone())
            query.assert_not_called()
            r.PHONE_PIN.write_bytes(b'a'*64)
            query.return_value='VID_04E8&PID_6860 '+'a'*64
            r.identity102(sim.phone(r.NORMAL,port='1-2'))
            with self.assertRaises(r.Blocked):
                r.identity102(sim.phone())
            query.return_value='VID_18D1&PID_2D01 '+'b'*64
            with self.assertRaises(r.Blocked):
                r.identity102(sim.phone())

    def recovery(self):
        case=sim.Recovery()
        case.setUp()
        case.rows=[[sim.phone(port='1-2')],[sim.phone(port='1-2')],[sim.phone(r.NORMAL,4,port='1-2')]]
        return case

    def test_return_on_same_port(self):
        case=self.recovery()
        verify=Mock()
        self.assertEqual(case.execute(port='1-2',verify=verify),'returned')
        self.assertEqual(verify.call_count,3)
        self.assertEqual(case.events.count('svc usb setFunctions'),1)

    def test_identity_change_before_switch(self):
        for sequence in ([r.Blocked()],[None,r.Blocked()]):
            case=self.recovery()
            with self.assertRaises(r.Blocked):
                case.execute(port='1-2',verify=Mock(side_effect=sequence))
            self.assertNotIn('svc usb setFunctions',case.events)

    def test_no_following_phone_across_ports(self):
        case=self.recovery()
        case.rows[-1]=[sim.phone(r.NORMAL,4,port='1-1')]
        with self.assertRaises(r.Blocked):
            case.execute(port='1-2',verify=Mock())
        self.assertEqual(case.events.count('svc usb setFunctions'),1)

    def test_changed_identity_stops_before_any_open(self):
        import test_inventory95 as usb
        from dataclasses import replace
        from oasis90_fast import _revalidate102
        backend=usb.Sim()
        backend.rows=[replace(usb.NORMAL,port='1-2')]
        backend.release.set()
        backend.get_device=Mock(side_effect=AssertionError('unauthorized open'))
        backend.retry_pending_control=Mock()
        with patch('gd13my_usb_pc.PyUsb',return_value=backend),patch('gd13my_usb_pc.libusb_path'):
            p=usb.Samsung('1-2')
        p.controller=usb.configured(usb.Sim()).controller
        p.before_open=lambda d:_revalidate102(p,d)
        p.notify=Mock()
        p.next_poll=0.
        with patch.object(r,'identity102',side_effect=r.Blocked('different phone')) as verify:
            self.assertFalse(p.poll())
            verify.assert_called_once_with(backend.rows[0])
        backend.retry_pending_control.assert_not_called()
        backend.get_device.assert_not_called()
        self.assertIsNone(p.device)

    def test_inventory_second_port_no_recheck_on_live_link(self):
        import test_inventory95 as usb
        from dataclasses import replace
        backend=usb.Sim()
        backend.rows=[replace(usb.AOA,port='1-2')]
        backend.release.set()
        with patch('gd13my_usb_pc.PyUsb',return_value=backend),patch('gd13my_usb_pc.libusb_path'):
            p=usb.Samsung('1-2')
        p.controller=usb.configured(usb.Sim()).controller
        p.seen_samsung=True
        p.config=1
        p.device=backend.rows[0]
        p.link=usb.SimpleNamespace(transport='winusb-direct')
        p.before_open=Mock(side_effect=AssertionError('live link'))
        worker=usb.Inventory(p)
        self.addCleanup(worker.close)
        self.assertTrue(worker.start())
        self.assertEqual(worker.finish(),backend.rows)
        p.before_open.assert_not_called()
        p.port='1-1'
        self.assertFalse(worker.start())
