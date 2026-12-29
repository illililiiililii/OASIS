"""PC52 owner, detach and blocked USB scan regression. No OS device is touched."""
from concurrent.futures import ThreadPoolExecutor,wait
from dataclasses import replace
from threading import Event,get_ident
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock,patch

from i30_receiver.usb_pc import PyUsb,TransportError
from i30_receiver.transport import Device
from oasis_live_phone import Samsung
from oasis95_inventory import Inventory


AOA=Device('1-1',0x18d1,0x2d01,5)
NORMAL=Device('1-1',0x04e8,0x6860,3)


class Sim(PyUsb):
    def __init__(self):
        self.inventory={}
        self.control_handles={}
        self.reads=[]
        self.publications=[]
        self.open_accessory=Mock(side_effect=AssertionError('unexpected acquisition'))
        self.release=Event()
        self.entered=Event()
        self.rows=[AOA]

    def read_inventory(self):
        self.reads.append(get_ident())
        self.entered.set()
        if not self.release.wait(4):
            raise TimeoutError('test did not release enumeration')
        if isinstance(self.rows,Exception):
            raise self.rows
        return {row:object() for row in self.rows}

    def publish_inventory(self,rows):
        self.publications.append(get_ident())
        return super().publish_inventory(rows)


def configured(backend):
    with patch('gd13my_usb_pc.PyUsb',return_value=backend),patch('gd13my_usb_pc.libusb_path'):
        p=Samsung()
    p.seen_samsung=True
    p.device=AOA
    p.raw=object()
    p.link=SimpleNamespace(transport='winusb-direct',close=Mock(),device=p.raw)
    p.config=1
    p.controller=SimpleNamespace(connected=True,pending_reads={},set_cable=Mock(),retry_bulk_reads=Mock(return_value=True))
    p.next_poll=0.
    return p


class TestInventory(TestCase):
    def setUp(self):
        self.b=Sim()
        self.p=configured(self.b)
        self.w=Inventory(self.p)
        self.addCleanup(self.b.open_accessory.assert_not_called)
        self.addCleanup(self.w.close)
        self.addCleanup(self.b.release.set)
        timer=patch('gd13my_usb_pc.monotonic',return_value=1.)
        self.clock=timer.start()
        self.addCleanup(timer.stop)

    def begin(self):
        self.assertFalse(self.p.poll())
        self.assertTrue(self.b.entered.wait(1))
        self.assertTrue(self.w.pending)
        self.assertFalse(self.w.ready())
        self.assertEqual(self.p.next_poll,1.25)
        self.assertEqual(self.b.publications,[])
        self.assertEqual(self.b.inventory,{})

    def ready(self):
        self.b.release.set()
        wait([self.w.task],timeout=1.)
        self.assertTrue(self.w.ready())
        self.clock.return_value=1.1

    def test_order_and_bulk(self):
        self.begin()
        self.p.controller.pending_reads[1]=True
        self.assertTrue(self.p.poll())
        self.assertFalse(self.p.poll())
        self.p.controller.retry_bulk_reads.assert_called_once()
        self.ready()
        self.assertFalse(self.p.poll())
        self.assertIs(self.p.device,AOA)
        self.assertEqual(self.p.next_poll,1.25)
        self.assertNotEqual(self.b.reads,[get_ident()])
        self.assertEqual(len(self.b.reads),1)
        self.assertEqual(self.b.publications,[get_ident()])
        self.assertEqual(list(self.b.inventory),[AOA])
        self.p.controller.pending_reads.clear()
        self.clock.return_value=1.24999
        self.assertFalse(self.p.poll())
        self.assertFalse(self.w.pending)
        self.clock.return_value=1.25
        self.assertFalse(self.p.poll())
        self.assertTrue(self.w.pending)

    def test_deadline_joins_existing_scan(self):
        self.begin()
        self.clock.return_value=1.251
        self.assertRaises(RuntimeError,self.w.start)
        original=self.w.task.result
        def finish():
            self.b.release.set()
            return original()
        with patch.object(self.w.task,'result',side_effect=finish) as done:
            self.assertFalse(self.p.poll())
            done.assert_called_once()
        self.assertEqual(len(self.b.reads),1)
        self.assertEqual(self.b.publications,[get_ident()])
        self.assertEqual(self.w.joined,1)
        self.assertFalse(self.w.pending)

    def test_replacement_never_opens(self):
        self.begin()
        link=self.p.link
        self.b.rows=[replace(AOA,address=6)]
        self.ready()
        self.assertTrue(self.p.poll())
        link.close.assert_called_once()
        self.p.controller.set_cable.assert_called_once_with(False)
        self.assertIsNone(self.p.device)
        self.assertEqual(self.p.next_poll,1.85)

    def test_removed(self):
        self.begin()
        self.b.rows=[]
        self.ready()
        self.assertTrue(self.p.poll())
        self.assertIsNone(self.p.link)

    def test_filter_is_identical(self):
        for rows in ([AOA,replace(AOA,address=9)],[replace(AOA,mass_storage=True)],[replace(AOA,vendor=1)]):
            self.b.rows=rows
            self.p.next_poll=0
            self.assertFalse(self.p.poll())
            self.ready()
            self.assertRaises(ValueError,self.p.poll)
            self.assertRaises(ValueError,self.b.devices)
            self.assertFalse(self.w.pending)
            self.assertEqual(self.b.publications[-2:],[get_ident()]*2)

    def test_transport_error_does_not_publish(self):
        self.begin()
        self.b.rows=TransportError('test')
        self.ready()
        self.assertFalse(self.p.poll())
        self.assertFalse(self.w.pending)
        self.assertIn('장치 열거',self.p.last_status)
        self.assertEqual(self.w.failed,1)
        self.assertEqual(self.b.publications,[])

    def test_reconnect_drops_unconsumed_snapshot(self):
        self.begin()
        self.ready()
        self.p.reconnect()
        self.assertFalse(self.w.pending)
        self.assertIsNone(self.p.device)
        self.assertEqual(self.b.publications,[])
        self.assertEqual(self.b.inventory,{})
        self.assertEqual(self.w.discarded,1)

    def test_stale_identity_never_published(self):
        self.begin()
        self.ready()
        self.p.device=replace(AOA)
        self.assertRaises(RuntimeError,self.p.poll)
        self.assertEqual(self.b.publications,[])

    def test_no_worker_for_initial_or_transition(self):
        for k,v in [('config',0),('device',None),('device',NORMAL),('port','1-2'),('link',None),
                    ('seen_samsung',False),('version_deadline',1),('recovery_candidate',AOA),
                    ('switch_requested',NORMAL),('retiring_handles',(1,2)),('closed',True)]:
            with patch.object(self.p,k,v):
                self.assertFalse(self.w.start(),k)
        self.p.link.transport='libusb'
        self.b.release.set()
        self.assertFalse(self.p.poll())
        self.assertEqual(self.b.reads,[get_ident()])

    def test_thread_and_owner(self):
        self.assertRaises(ValueError,Inventory,self.p)
        with ThreadPoolExecutor(1) as pool:
            for method in (self.w.start,self.w.finish,self.w.discard,self.w.close):
                self.assertRaises(RuntimeError,pool.submit(method).result)

    def test_activation_requires_all_options(self):
        from oasis90_drive import scan_trial
        import os
        options=dict(OASIS_PC52_GUIDE='ready95',OASIS_PC52_SCAN='worker95',OASIS_PC52_PRESENT='event')
        with patch.dict(os.environ,options):
            self.assertTrue(scan_trial('bt-status'))
            self.assertFalse(scan_trial('bt-guide'))
            for key in options:
                with patch.dict(os.environ,{key:''}):
                    self.assertFalse(scan_trial('bt-status'))

    def test_standby_owns_cleanup_order(self):
        from contextlib import ExitStack
        from queue import SimpleQueue
        from oasis92_standby import Standby
        from gd13my_musb import HostMusb
        b=Sim()
        p=configured(b)
        p.controller=HostMusb(p)
        p.link=None
        released=[]
        def connect(stack,messages):
            stack.callback(lambda:released.append(p.inventory_worker is None))
            return p
        with ExitStack() as stack,patch('oasis92_standby.connect',connect),patch('oasis92_standby.receive_bt91'):
            port=Standby(stack,SimpleQueue(),Event())
            port.parallel_inventory=True
            self.assertFalse(port.poll())
            self.assertIsNone(p.inventory_worker)
            port.request.set()
            self.assertTrue(port.poll())
            self.assertIsInstance(p.inventory_worker,Inventory)
            self.assertFalse(b.reads)
        self.assertEqual(released,[True])

    def test_counters_on_owner_only(self):
        records=[]
        self.w.report=lambda *values:records.append((get_ident(),values))
        self.b.release.set()
        for i in range(1,122):
            self.clock.return_value=float(i)
            self.assertFalse(self.p.poll())
            wait((self.w.task,),timeout=1)
            self.assertTrue(self.w.ready())
            self.assertFalse(self.p.poll())
        self.assertEqual(records,[(get_ident(),('scan95',i,i,0,0,0)) for i in (1,120)])

    def test_closed_report_pipe_preserves_detach(self):
        self.w.report=Mock(side_effect=BrokenPipeError())
        self.begin()
        self.b.rows=[]
        self.ready()
        self.assertTrue(self.p.poll())
        self.assertIsNone(self.p.device)
        self.assertIsNone(self.w.report)
