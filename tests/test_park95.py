"""Post-release desktop handback. Real byte locks on temporary files, no USB I/O."""
from contextlib import ExitStack
from pathlib import Path
from queue import SimpleQueue
from tempfile import TemporaryDirectory
from threading import Event
from types import SimpleNamespace
import unittest
from unittest.mock import Mock,patch

from gd13my_musb import HostMusb
from oasis92_standby import Standby
import oasis92_relink as relink
from test_route90 import Status,EVENTS
from view_gd13my import WindowedRun


class Phone:
    def __init__(self,port):
        self.requested_port=port
        self.controller=HostMusb(self)
        self.closed=False
        self.version_deadline=self.bulk_reader=self.bulk_input=None
        self.device=self.raw=self.link=self.retiring_handles=None
        self.shutdown_calls=0

    def shutdown(self):
        self.shutdown_calls+=1
        self.closed=True
        self.controller.set_cable(False)


class Guest(Status,WindowedRun):
    park95_enabled=True
    session94=False


class Park(unittest.TestCase):
    def setUp(self):
        self.fixture=ExitStack()
        self.addCleanup(self.fixture.close)
        self.stack=ExitStack()
        self.addCleanup(self.stack.close)
        self.work=Path(self.fixture.enter_context(TemporaryDirectory()))
        self.lock=self.work/'phone.lock'
        self.fixture.enter_context(patch('oasis90_drive.WORK',self.work))
        self.fixture.enter_context(patch.object(relink,'LOCK',self.lock))
        self.factory=self.fixture.enter_context(patch('oasis90_fast._claim',side_effect=self.create))
        self.rx=self.fixture.enter_context(patch('oasis92_standby.receive_bt91'))
        self.fixture.enter_context(patch('oasis90_fast.metric'))
        self.fixture.enter_context(patch('oasis92_standby.metric'))
        self.g=g=Guest()
        g.rear_camera=None
        g.micom=SimpleNamespace(rear_view_active=False)
        g.controls=SimpleQueue()
        self.close=Event()
        self.s=g.phone_port=Standby(self.stack,g.messages,self.close)
        self.s.restore_cores=Mock()
        self.s.request.set()
        self.assertTrue(self.s.poll())
        self.first=self.s.phone
        self.owner=self.first.desktop_owner
        self.bus=self.first.controller
        self.bus.packed_irq89=True
        self.signal('attach','auth','frame')

    def create(self,stack,messages,port,owner):
        phone=Phone(port)
        phone.desktop_owner=owner
        stack.callback(phone.shutdown)
        return phone

    def signal(self,*events,consume=True):
        for event in events:
            marker,=[key for key,value in EVENTS.items() if value==event]
            self.g.uart.output.extend(marker)
        if consume:
            self.g.service_usb_test()

    def click(self,ticket):
        self.g.controls.put(('park95',ticket))
        self.assertTrue(self.g.service_panel())

    def park(self):
        self.signal('release','cleanup')
        ticket=self.g.park95_ticket
        self.assertIsNotNone(ticket)
        self.click(ticket)
        self.assertIsNone(self.s.phone)
        self.assertTrue(self.owner.parked)
        self.assertIs(self.s.controller.transport,self.s)

    def test_lock_and_receiver_survive_repeated_claims(self):
        for _ in range(5):
            previous=self.s.phone
            self.park()
            self.assertEqual(previous.shutdown_calls,1)
            with self.assertRaises(relink.Blocked),relink.ownership(self.lock):
                self.fail('second USB owner')
            self.s.request.set()
            self.assertTrue(self.s.poll())
            self.assertIs(self.s.controller,self.bus)
            self.assertIs(self.bus.transport,self.s.phone)
            self.assertIs(self.s.phone.desktop_owner,self.owner)
            self.assertFalse(self.owner.parked)
            self.assertTrue(self.bus.packed_irq89)
            self.assertNotEqual(previous,self.s.phone)
            self.signal('attach','auth','frame')
        self.stack.close()
        self.s.restore_cores.assert_called_once_with()
        self.rx.assert_called_once_with(self.g.messages,guarded=True)
        self.assertEqual(self.s.phone.shutdown_calls,1)
        with relink.ownership(self.lock):
            self.assertFalse(self.owner.active)

    def test_queued_old_click_and_stock_yield(self):
        self.signal('yield')
        self.click(None)
        self.signal('release')
        ticket=self.g.park95_ticket
        self.signal('attach','auth','frame',consume=False)
        self.click(ticket)
        self.signal('cleanup')
        self.click(ticket)
        self.assertIs(self.s.phone,self.first)
        self.assertFalse(self.first.closed)

    def test_never_park_during_io_or_reverse(self):
        self.signal('version-failed')
        for obj,attr,value in [(self.bus,'setup',object()),(self.bus,'dma_requests',{1}),
                               (self.bus,'pending_reads',{2}),(self.first,'retiring_handles',(1,2)),
                               (self.first,'version_deadline',10),(self.g.micom,'rear_view_active',True),
                               (self.s,'parallel_inventory',True)]:
            with patch.object(obj,attr,value):
                self.click(self.g.park95_ticket)
                self.assertIs(self.s.phone,self.first)
                self.assertFalse(self.owner.parked)
        self.close.set()
        self.click(self.g.park95_ticket)
        self.assertFalse(self.first.closed)

    def test_recovery_rejects_live_expired_and_busy_owner(self):
        with patch.object(relink,'recover',return_value='returned') as do,patch('gd13my_usb_pc.PyUsb'),patch('gd13my_usb_pc.libusb_path'):
            with self.assertRaises(relink.Blocked):
                relink._restore(self.owner,self.close)
            self.park()
            with self.owner.gate:
                self.s.request.set()
                self.assertFalse(self.s.poll())
                with self.assertRaises(relink.Blocked):
                    relink._restore(self.owner,self.close)
            self.assertFalse(self.s.poll())
            self.assertEqual(relink._restore(self.owner,self.close),'returned')
            self.stack.close()
            with self.assertRaises(relink.Blocked):
                relink._restore(self.owner,self.close)
            do.assert_called_once()

    def test_rejected_reenrollment_keeps_claim_parked(self):
        self.park()
        self.factory.side_effect=ValueError('not normal')
        self.s.request.set()
        self.assertFalse(self.s.poll())
        self.assertIsNone(self.s.phone)
        self.assertTrue(self.owner.parked)
        self.assertFalse(self.s.poll())
        self.rx.assert_called_once()
