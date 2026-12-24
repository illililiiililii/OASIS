import unittest
from types import SimpleNamespace as N
from unittest.mock import patch


class Phone76(unittest.TestCase):
    def test_port_selection_does_not_enroll_aoa(self):
        from oasis_live_phone import Samsung, PhonePort
        phone = Samsung.__new__(Samsung)
        rows = []
        phone.backend = N(devices=lambda: rows)
        with patch.object(PhonePort, '__init__', return_value=None):
            with self.assertRaises(ValueError):
                phone.__init__('auto')
            phone.__init__('1-2')
        def item(port='1-2', vendor=0x04e8, product=0x6860, storage=False):
            return N(port=port, vendor=vendor, product=product, mass_storage=storage)

        for rows in ([], [item('1-1')], [item(storage=True)], [item(), item()],
                     [item(vendor=0x18d1, product=0x2d01)], [item(product=0x1111)]):
            with self.assertRaises(ValueError):
                phone.require_normal()
        rows = [item()]
        phone.require_normal()
        self.assertFalse(phone.seen_samsung)
        rows = [item(vendor=0x18d1, product=0x2d01)]
        with self.assertRaises(ValueError):
            phone.backend.devices()
        aoa = rows
        rows = [item()]
        self.assertEqual(phone.backend.devices(), rows)
        rows = aoa
        self.assertEqual(phone.backend.devices(), aoa)

    def test_floor_is_not_signal(self):
        from oasis75_route import levels
        self.assertEqual(levels([1.e-9]*30)['above_90dbfs'], 0)
        self.assertEqual(levels([0., 1.e-9, .005, .1])['above_90dbfs'], 2)
        for p in ([], [float('nan')], [-1.0], [1.01]):
            with self.assertRaises(ValueError):
                levels(p)
