from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from probe_gd13my_phone import InterfaceNotReady, LiveUsbClient, UsbClient, attach, run_probe
from i30_receiver.transport import Device, TransportError


def interface(number, subclass, endpoints):
    class Interface(list):
        bInterfaceNumber = number
        bAlternateSetting = 0
        bInterfaceClass = 0xff
        bInterfaceSubClass = subclass
        bInterfaceProtocol = 0
        bNumEndpoints = len(endpoints)

    return Interface(SimpleNamespace(bEndpointAddress=address, bmAttributes=2, wMaxPacketSize=512, bInterval=0)
                     for address in endpoints)


class LivePhoneProbeTests(unittest.TestCase):
    def test_attach_releases_failed_control_preflight_and_keeps_both_errors(self):
        backend = Mock()
        device = Device('1-2', 0x04e8, 0x6860, 6)
        preflight = TransportError('configuration not readable')
        backend.control.side_effect = preflight
        backend.release_control.side_effect = TransportError('release failed')

        with self.assertRaises(TransportError) as failure:
            attach(backend, device, Path('bench.dll'), Mock())

        self.assertIs(failure.exception, preflight)
        self.assertIn('release failed', failure.exception.__notes__[0])
        backend.release_control.assert_called_once_with(device)

    def test_maps_bulk_endpoints_to_the_opened_interface(self):
        backend = Mock()
        backend.get_device.return_value.bDeviceClass = 0
        device = SimpleNamespace(vendor=0x18d1, product=0x2d01)
        link = SimpleNamespace(interface_number=1, interface_class=0xff, interface_subclass=0,
                               interface_protocol=0)
        with (patch.object(UsbClient, '__init__', return_value=None),
              patch.object(UsbClient, 'load_descriptors') as load):
            LiveUsbClient(Path('bench.dll'), backend, device,
                          [interface(0, 0x42, [0x83, 0x03]), interface(1, 0, [0x81, 0x01])], link)
        _, interfaces, selected, endpoints = load.call_args.args
        self.assertEqual(len(interfaces), len(endpoints))
        self.assertEqual(selected, 1)
        self.assertEqual([[value[2] for value in group] for group in endpoints], [[0x83, 0x03], [0x81, 0x01]])

    def test_retries_existing_accessory_during_driver_startup(self):
        backend, log = Mock(), Mock()
        device = Device('1-2', 0x18d1, 0x2d01, 7)
        backend.devices.return_value = [device]
        with (patch('probe_gd13my_phone.attach', side_effect=[
                  InterfaceNotReady('driver starting'), {'accepted': True, 'signals': ['Ready']}]) as attach,
              patch('probe_gd13my_phone.sleep')):
            run_probe(backend, '1-2', Path('bench.dll'), log)
        self.assertEqual(attach.call_count, 2)
        log.assert_called_with('arm_aa_version_verified', projection=False)
