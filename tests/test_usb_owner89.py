"""Delayed IN completions, no device opened."""
from concurrent.futures import Future
from unittest import TestCase
from unittest.mock import Mock
from gd13my_usb_pc import PhonePort, UsbTransferPending, UsbTransferError


class TestOwner(TestCase):
    def port(self):
        p=PhonePort.__new__(PhonePort)
        p.bulk_input=None
        p.bulk_reader,p.record_bulk,p.backend=Mock(),Mock(),Mock()
        f=p.bulk_reader.submit.return_value=Future()
        link=Mock()
        with self.assertRaises(UsbTransferPending):p.read_bulk_packet(link,0x81,512)
        return p,f,link

    def test_mismatch_cannot_consume_or_replace(self):
        for before in (True,False):
            for index in range(3):
                p,f,link=self.port()
                arg=[link,0x81,512]
                arg[index]=(Mock(),0x82,64)[index]
                if before:f.set_result(bytes(512))
                with self.assertRaises(UsbTransferError):p.read_bulk_packet(*arg)
                p.record_bulk.assert_not_called()
                self.assertIs(p.bulk_input,f)
                if not before:f.set_result(bytes(512))
                self.assertEqual(p.read_bulk_packet(link,0x81,512),bytes(512))
                p.record_bulk.assert_called_once_with('in',0x81,512,512)
                p.bulk_reader.submit.assert_called_once_with(p.backend.invoke,link.device.read,129,512,timeout=15)
                self.assertIsNone(p.bulk_owner)

    def test_oversize_cancel_or_short(self):
        for length in (None,0,17,511,512,513):
            p,f,link=self.port()
            if length is None:f.cancel()
            else:f.set_result(bytes(length))
            if length is None or length>512:
                with self.assertRaises(UsbTransferError):p.read_bulk_packet(link,129,512)
                self.assertIn('error',p.record_bulk.call_args.kwargs)
            else:
                self.assertEqual(p.read_bulk_packet(link,129,512),bytes(length))
            self.assertIsNone(p.bulk_owner)
            self.assertIsNone(p.bulk_input)

    def test_reset_releases_only_drained_owner(self):
        for ready in (False,True):
            p,f,link=self.port()
            if ready:f.set_result(b'prior')
            p.reset()
            self.assertTrue(f.done())
            self.assertIsNone(p.bulk_input)
            self.assertIsNone(p.bulk_owner)
            new=p.bulk_reader.submit.return_value=Future()
            new.set_result(b'same pipe, new generation')
            self.assertEqual(p.read_bulk_packet(link,129,512),new.result())
            self.assertEqual(p.bulk_reader.submit.call_count,2)
