"""Exercise the controlled peer using actual MUSB REQUEST/IRQ semantics."""
import unittest
from unittest.mock import Mock
from gd13my_musb import HostMusb,REQUEST,RX_READY,INTRRX,HOST_BULK_ERROR,UsbTransferError
from check89_guest import Pending89


class Peer89(unittest.TestCase):
    def setUp(self):
        p=self.peer=Pending89.__new__(Pending89)
        p.outgoing=bytearray()
        p.transfers=[]
        p.clock=lambda:456
        p.startup_configured=p.video_started=True
        p.wire=Mock()
        h=p.controller=HostMusb(p)
        h.set_cable(True)
        h.write(0x114,2,512)
        h.write(0x11c,1,0x21)

    def wait(self):
        h=self.peer.controller
        h.write(0x116,2,REQUEST)
        self.assertEqual(h.read(0x116,2),REQUEST)
        self.assertEqual(h.read(INTRRX,2),0)
        self.assertEqual(h.pending_reads,{1})
        self.peer.wire.consume.assert_not_called()
        return h

    def test_resume_once(self):
        p=self.peer
        h=self.wait()
        self.assertFalse(h.retry_bulk_reads())
        self.assertEqual(p.idle_requests,2)
        p.outgoing.extend(b'1234')
        self.assertTrue(h.retry_bulk_reads())
        self.assertFalse(h.retry_bulk_reads())
        self.assertEqual(h.read(INTRRX,2),2)
        self.assertEqual(h.read(0x116,2),RX_READY)
        self.assertEqual(h.read(0x118,2),4)
        self.assertEqual(h.read(0x24,4),0x34333231)
        self.assertEqual(p.transfers,[('in',4)])
        p.wire.consume.assert_called_once()
        self.assertEqual(p.wire.consume.call_args.args[0],4)

    def test_discard_on_disconnect(self):
        h=self.wait()
        h.set_cable(False)
        self.assertEqual(h.read(0x116,2),HOST_BULK_ERROR)
        self.assertEqual(h.read(INTRRX,2),2)
        self.assertFalse(h.pending_reads)
        self.peer.wire.consume.assert_not_called()

    def test_unrelated_endpoint_and_flush(self):
        h=self.wait()
        h.write(0x116,2,16)
        self.assertEqual(h.read(INTRRX,2),0)
        self.assertFalse(h.pending_reads)
        self.peer.outgoing.extend(b'5678')
        self.assertFalse(h.retry_bulk_reads())
        self.peer.wire.consume.assert_not_called()
        self.peer.outgoing.clear()
        with self.assertRaises(UsbTransferError):self.peer.read(0x82,512)
