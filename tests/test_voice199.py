"""The native split route and previous combined-focus run must stay distinct."""
import unittest
from types import SimpleNamespace
from check104_external import Guidance,verify
from check199_profile import Prompt,tag_for,source,confirm
from check199_capture import pilot
from check150_burst import INTERVAL


class Voice199(unittest.TestCase):
    def test_input(self):
        self.assertEqual(len(pilot()),12*2048)
        self.assertEqual(len({pilot()[i:i+128] for i in range(0,len(pilot()),128)}),192)
        with self.assertRaises(AssertionError):
            source(bytes(640))

    def test_isolation(self):
        self.assertEqual(len({tag_for(p,'1') for p in ('TracePacket','TraceFixed','Packet','Fixed','TraceRejoinPacket')}),5)
        for profile,n in [('Fixed','../'),('Fixed',''),('Fixed','１'),('Other','1')]:
            with self.assertRaises(ValueError):tag_for(profile,n)

    def test_focus(self):
        for peer,reply in ((Guidance,1),(Prompt,2)):
            g=SimpleNamespace(mode='request',expected_guide=peer.expected_guide)
            wrong=SimpleNamespace(channel=0,code=19,payload=bytes([8,3-reply,16,0]))
            with self.assertRaises(AssertionError):Guidance.handle(g,wrong)
        report=dict(tls=True,lcd=True,external=dict(mode='done',decisions=[
            ['startup',6],['request',2],['rejoin',6]],prompt=[[i*INTERVAL,i+3] for i in range(12)],
            sent=12,payload_bytes=[2048]*12,min_interval_ticks=INTERVAL))
        with self.assertRaises(AssertionError):verify(report)
        report['external']['decisions'][1][1]=1
        with self.assertRaises(AssertionError):confirm(report)
