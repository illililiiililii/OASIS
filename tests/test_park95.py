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
    inventory_worker=None

    def __init__(self,port):
        self.requested_port=port
        self.controller=HostMusb(self)
        self.closed=False
        self.version_deadline=self.bulk_reader=self.bulk_input=None
        self.device=self.raw=self.link=self.retiring_handles=None
        self.shutdown_calls=0

    def shutdown(self):
        assert self.inventory_worker is None
        self.shutdown_calls+=1
        self.raw=self.link=self.device=None
        self.closed=True
        self.controller.set_cable(False)


class Guest(Status,WindowedRun):
    park95_enabled=True
    session94=False


class Desktop:
    parallel=False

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
        self.s.parallel_inventory=self.s.rejoin_inventory=self.parallel
        self.s.restore_cores=Mock()
        self.s.request.set()
        self.assertTrue(self.s.poll())
        self.first=self.s.phone
        self.owner=self.first.desktop_owner
        self.bus=self.first.controller
        self.bus.packed_irq89=True
        self.signal('attach','auth','frame')

    def create(self,stack,messages,port,owner):
        # The live selector resolves an unspecified port after taking the lock.
        phone=Phone('1-1' if port is None else port)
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


class Park(Desktop,unittest.TestCase):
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
        with patch.object(relink,'recover',return_value='returned') as do, \
             patch.object(relink,'approved102',return_value=SimpleNamespace(port='1-1')) as approved, \
             patch('gd13my_usb_pc.PyUsb'),patch('gd13my_usb_pc.libusb_path'):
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
            approved.assert_called_once()
            do.assert_called_once()
            self.assertEqual(do.call_args.kwargs['port'],'1-1')
            self.assertIs(do.call_args.kwargs['verify'],relink.identity102)

    def test_rejected_reenrollment_keeps_claim_parked(self):
        self.park()
        self.factory.side_effect=ValueError('not normal')
        self.s.request.set()
        self.assertFalse(self.s.poll())
        self.assertIsNone(self.s.phone)
        self.assertTrue(self.owner.parked)
        self.assertFalse(self.s.poll())
        self.rx.assert_called_once()

class Parallel(Desktop,unittest.TestCase):
    parallel=True

    def test_five_repeated_pools(self):
        from oasis95_inventory import Inventory
        for _ in range(5):
            p=self.s.phone
            w=p.inventory_worker
            self.assertIsInstance(w,Inventory)
            self.assertIs(self.s.owned_worker,w)
            self.assertIs(w.phone,p)
            self.park()
            self.assertIsNone(p.inventory_worker)
            self.assertIsNone(self.s.owned_worker)
            self.assertEqual(p.shutdown_calls,1)
            with self.assertRaises(RuntimeError):
                w.pool.submit(lambda:None)
            with self.assertRaises(relink.Blocked),relink.ownership(self.lock):
                self.fail('must retain the desktop lock')
            self.s.request.set()
            self.assertTrue(self.s.poll())
            self.assertIsNot(w,self.s.phone.inventory_worker)
            self.assertIs(self.s.phone.controller,self.bus)
            self.signal('attach','auth','frame')
        self.stack.close()
        self.assertIsNone(self.s.phone.inventory_worker)
        self.assertEqual(self.s.phone.shutdown_calls,1)
        self.rx.assert_called_once()

    def test_pending_and_ready_scan_must_first_be_consumed(self):
        from test_inventory95 import Sim,AOA
        from threading import get_ident
        p=self.s.phone
        w=p.inventory_worker
        p.backend=b=Sim()
        self.addCleanup(b.release.set)
        p.config=1
        p.port='1-1'
        p.seen_samsung=True
        p.device=AOA
        p.link=SimpleNamespace(transport='winusb-direct')
        p.recovery_candidate=p.switch_requested=None
        p.checked_inventory=Mock(side_effect=lambda devices:devices)
        self.bus.set_cable(True)
        self.assertTrue(w.start())
        self.assertTrue(b.entered.wait(1))
        self.signal('release','cleanup')
        ticket=self.g.park95_ticket
        self.click(ticket)
        self.assertIs(self.s.phone,p)
        self.assertFalse(p.closed)
        self.assertTrue(w.pending)
        self.assertFalse(w.ready())
        b.release.set()
        w.task.result(timeout=1)
        self.click(ticket)
        self.assertIs(self.s.phone,p)
        self.assertFalse(p.closed)
        self.assertTrue(w.pending)
        self.assertFalse(b.publications)
        w.finish()
        self.assertEqual(b.publications,[get_ident()])
        p.checked_inventory.assert_called_once()
        self.click(ticket)
        self.assertTrue(p.closed)
        self.assertIsNone(p.inventory_worker)
        self.assertIsNone(self.s.phone)
        self.assertTrue(self.owner.parked)

    def test_wrong_owner_and_mismatched_worker(self):
        self.signal('release')
        w=self.first.inventory_worker
        for obj,key,val in [(self.s,'owned_worker',None),(w,'owner',-1),(w,'phone',None),
                            (self.first,'inventory_worker',None),(self.s,'rejoin_inventory',False),
                            (self.s,'parallel_inventory',False),(self.g.micom,'rear_view_active',True)]:
            with patch.object(obj,key,val):
                self.click(self.g.park95_ticket)
                self.assertFalse(self.first.closed)
                self.assertIs(self.s.phone,self.first)

    def test_guarded_entry(self):
        import os
        from oasis90_drive import rejoin_trial,scan_trial
        opts=dict(OASIS_PC52_GUIDE='prime95',OASIS_PC52_PRESENT='event',OASIS_PC52_SCAN='rejoin95')
        with patch.dict(os.environ,opts):
            self.assertTrue(scan_trial('bt-status') and rejoin_trial('bt-status'))
            for edition in ('bt-guide','bt-rows','enhanced','basic'):
                self.assertFalse(scan_trial(edition) or rejoin_trial(edition))
            for key in opts:
                with patch.dict(os.environ,{key:''}):
                    self.assertFalse(scan_trial('bt-status') or rejoin_trial('bt-status'))
            with patch.dict(os.environ,OASIS_PC52_SCAN='worker95'):
                self.assertTrue(scan_trial('bt-status'))
                self.assertFalse(rejoin_trial('bt-status'))
