import unittest
from threading import Event
from check89_inputs import Replay,Inputs,CONTACT


class Baseline:
    commands=[(CONTACT+20,'map','rear'),(CONTACT+40,'camera','clear')]
    def __init__(self,wall,visible=True):
        self.early=Replay()
        self.wall=wall
        self.visible=visible
        self.step=self.consent=self.next_poll_units=0
        self.closing=Event()
        self.clock_units=CONTACT-16
        self.calls=[]

    def clock_ticks(self):return self.clock_units

    def poll_devices(self,cpu):
        if self.clock_units<self.next_poll_units:return
        self.calls.append(self.clock_units)
        self.next_poll_units=self.clock_units+8
        if self.wall:self.publish_frame()

    def publish_frame(self):
        if self.visible and not self.consent and self.early.accept_consent(self):
            self.consent=1
        self.operator_input()

    def operator_input(self):
        if self.step<len(self.commands) and self.clock_units>=self.commands[self.step][0]:
            self.step+=1


class Trial(Inputs,Baseline):pass


class Timing(unittest.TestCase):
    def test_host_publication_not_required_and_no_double_trigger(self):
        for every in [True,False]:
            g=Trial(every)
            for t in range(CONTACT-16,CONTACT+48):
                g.clock_units=t
                g.poll_devices(None)
                self.assertEqual(g.clock_units,t)
            self.assertEqual(g.calls,list(range(CONTACT-16,CONTACT+48,8)))
            self.assertEqual(g.early.verify(g),[
                ['consent',CONTACT,CONTACT],['rear',CONTACT+20,CONTACT+24],
                ['clear',CONTACT+40,CONTACT+40]])

    def test_missing_contact(self):
        g=Trial(False,False)
        g.clock_units=CONTACT
        with self.assertRaisesRegex(RuntimeError,'missing'):g.poll_devices(None)
        self.assertFalse(g.consent)
        self.assertEqual(g.early.log,[])

    def test_closed(self):
        g=Trial(False)
        g.closing.set()
        g.clock_units=CONTACT+50
        g.poll_devices(None)
        self.assertEqual(g.early.log,[])
        with self.assertRaises(AssertionError):g.early.verify(g)

    def test_factory_input_is_a_separate_fixture(self):
        from check89_sync import contact
        self.assertEqual(contact('Select'),CONTACT)
        for name in ('RefSelect','RefStock','RefBasic','RefFirst','RefUndo','RefFirstUndo',
                     'PaintControl','PaintDirect','PaintControl26','PaintDirect26'):
            g=Trial(False)
            g.commands=[]
            g.early=Replay(contact(name))
            g.clock_units=CONTACT
            g.poll_devices(None)
            self.assertFalse(g.consent)
            g.clock_units=7586601
            g.poll_devices(None)
            self.assertEqual(g.early.verify(g),[['consent',7586601,7586601]])
        self.assertRaises(ValueError,Replay,7586602)


class SerialTests(unittest.TestCase):
    def fixture(self):
        from check89_inputs import SerialInputs
        class Panel(Baseline):
            phone_port=None
            wait_for_navigation=True
            navigation_ready=False
            closing=Event()
            def poll_devices(self,cpu):
                if self.clock_units<self.next_poll_units:return
                self.next_poll_units=self.clock_units+8
                if self.wall>=self.next_serial_time:
                    self.next_serial_time=self.wall+1
                    self.calls.append(self.clock_ticks())
                    if self.clock_ticks()>=32768 and not self.navigation_ready:
                        self.navigation_ready=True
                        self.ready_ticks=self.clock_ticks()
        class TestPanel(SerialInputs,Panel):pass
        return TestPanel(0)

    def test_poll_never_overrides_missing_or_duplicate_guest_samples(self):
        for speed in (0,0.01,1,5000):
            g=self.fixture()
            for i,tick in enumerate((0,1,15,32767,32768,32775,32783,65535,65536,65543)):
                g.wall=i*speed
                g.clock_units=tick
                g.poll_devices(None)
            self.assertEqual(g.calls,[0,32775,65543])
            self.assertEqual(g.seeded_at,32775)
            self.assertEqual(g.early.log,[])
            self.assertEqual(g.step,0)

    def test_no_phone_or_bypassed_readiness(self):
        g=self.fixture()
        g.phone_port=object()
        self.assertRaises(ValueError,g.poll_devices,None)
        g.phone_port=None
        g.wait_for_navigation=False
        self.assertRaises(ValueError,g.poll_devices,None)


class CadenceTests(unittest.TestCase):
    def test_preview_is_driven_by_device_opportunities(self):
        from check89_inputs import CadenceInputs
        class Panel(Baseline):
            phone_port=None
            wait_for_navigation=True
            navigation_ready=False
            def poll_devices(self,cpu):
                if self.clock_units<self.next_poll_units:return
                self.next_poll_units=self.clock_units+8
                if self.wall>=self.next_frame_time:
                    self.calls.append(self.clock_ticks())
                    self.next_frame_time=self.wall+100
        class Trial89(CadenceInputs,Panel):pass
        for speed in (0,0.01,1,5000):
            g=Trial89(0)
            for i,tick in enumerate((0,7,8191,8192,8199,16385,32769)):
                g.wall=i*speed
                g.clock_units=tick
                g.poll_devices(None)
            self.assertEqual(g.calls,[0,8199,16385,32769])
            self.assertEqual(g.serial_second,1)
            self.assertEqual(g.preview_slot,4)
            self.assertEqual(g.early.log,[])
            self.assertEqual(g.step,0)
