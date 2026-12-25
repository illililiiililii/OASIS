"""PC pre-boot descriptor access. No real USB."""
import unittest
from types import SimpleNamespace as Obj
from unittest.mock import Mock
from i30_receiver.usb_pc import TransportError
from oasis58_live import config80


class Config(unittest.TestCase):
    def setUp(self):
        self.backend = b = Mock(spec=['devices','get_device','active_configuration','dispose'])
        self.candidate = Obj(vendor=0x04e8,product=0x6860,mass_storage=False)
        self.phone = Obj(backend=b,seen_samsung=True)
        b.devices.return_value=[self.candidate]
        self.raw=b.get_device.return_value=Obj(bDeviceClass=0)
        b.active_configuration.return_value=[Obj(bInterfaceClass=255)]

    def test_read(self):
        config80(self.phone)
        self.assertFalse(self.phone.seen_samsung)
        self.backend.dispose.assert_called_once_with(self.raw)

    def test_busy(self):
        def denied(raw):
            raise TransportError('failure') from PermissionError(13,'busy')
        self.backend.active_configuration.side_effect=denied
        with self.assertRaisesRegex(ValueError,'ownership'):
            config80(self.phone)
        self.assertFalse(self.phone.seen_samsung)
        self.backend.dispose.assert_called_once_with(self.raw)

    def test_accessory_not_enrolled(self):
        self.candidate.vendor=0x18d1
        self.candidate.product=0x2d01
        with self.assertRaises(ValueError):
            config80(self.phone)
        self.backend.get_device.assert_not_called()
        self.assertFalse(self.phone.seen_samsung)

    def test_storage(self):
        self.backend.active_configuration.return_value=[Obj(bInterfaceClass=8)]
        with self.assertRaises(ValueError):
            config80(self.phone)
        self.backend.dispose.assert_called_once_with(self.raw)
