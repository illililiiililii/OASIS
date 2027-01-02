"""Use the real desktop parser with fragmented, stale and reordered notifications."""
from unittest import TestCase
from types import SimpleNamespace
from test_r14_phone import Probe, EVENTS, STOPPED


def packet(tag):
    return next(k for k,v in EVENTS.items() if v == tag)


STEPS = ('attach','tls','request','auth','resume','frame','yield','resume','goodbye')


class Graceful(TestCase):
    def trial(self, stages=STEPS):
        g=Probe()
        g.observe_stop95=True
        for stage in stages:
            data=packet(stage)
            g.send(data[:5])
            g.send(data[5:])
        self.assertIsNone(g.park95_ticket)
        return g

    def test_manual_ticket_only_when_complete(self):
        g=self.trial()
        self.assertTrue(g.session94)
        g.send(STOPPED[:-1])
        self.assertTrue(g.session94)
        self.assertIsNone(g.park95_ticket)
        g.send(STOPPED[-1:])
        self.assertFalse(g.session94)
        self.assertIsNotNone(g.park95_ticket)
        g.send(packet('attach'))
        self.assertTrue(g.session94)
        self.assertIsNone(g.park95_ticket)

    def test_missing_evidence(self):
        for skip in ('tls','request','auth','frame','goodbye'):
            with self.subTest(skip=skip):
                g=self.trial([v for v in STEPS if v!=skip])
                g.send(STOPPED)
                self.assertTrue(g.session94)
                self.assertIsNone(g.park95_ticket)

    def test_stale(self):
        for cause in ('closed','reused','changed','attach','retire','projected','wrong-order','disabled'):
            with self.subTest(cause=cause):
                g=self.trial()
                if cause=='closed':g.phone_port.phone.closed=True
                if cause=='reused':g.phone_port.phone.version_packet=bytes(bytearray(b'reply'))
                if cause=='changed':g.phone_port.phone=SimpleNamespace(closed=False,version_packet=b'reply')
                if cause=='projected':g.projection=object()
                if cause=='retire':g.send(packet('retire'))
                if cause=='wrong-order':g.send(packet('auth'))
                if cause=='disabled':g.park95_enabled=False
                g.send(STOPPED+(packet('attach') if cause=='attach' else b''))
                self.assertTrue(g.session94)
                self.assertIsNone(g.park95_ticket)
