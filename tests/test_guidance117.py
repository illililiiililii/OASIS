"""Device attribution must not give credit for the other output."""
import unittest
from unittest.mock import Mock
from check89_closed import check_periods
from check117_voice import Streams117
from check89_guest import Transfers89
from gd13my_mmio import OmapSdMa


class Output117(unittest.TestCase):
    def test_media_and_voice_are_exclusive(self):
        s=dict(dma_periods=[147,147],guest_bytes=1176,queued_bytes=0,virtual_radio_selected=False)
        for guidance in (True,False):
            expected='dma_guidance_bytes' if guidance else 'dma_media_bytes'
            other='dma_media_bytes' if guidance else 'dma_guidance_bytes'
            sink=dict(s,**{expected:1176})
            self.assertEqual(check_periods(sink,320,guidance117=guidance),0)
            with self.assertRaises((AssertionError,KeyError)):
                check_periods(sink,320,guidance117=not guidance)
            for k,v in [(other,4),(expected,1175),('queued_bytes',1),('reset_discard_bytes',1)]:
                with self.assertRaises(AssertionError):
                    check_periods(dict(sink,**{k:v}),320,guidance117=guidance)

    def test_stream_cannot_be_relabelled(self):
        for d,hz,c,b in [(0,44100,2,16),(1,44100,1,16),(1,48000,2,16),(1,44100,2,8)]:
            t=Streams117(lambda:0)
            with self.assertRaises(AssertionError):
                t.open_stream(42,d,Mock(rate=hz,channels=c),b)
            self.assertFalse(t.has_stream(42))

    def test_destinations(self):
        t=object.__new__(Transfers89)
        self.assertEqual(t.destination89(),OmapSdMa.MCBSP_TX)
        t.guidance117=True
        self.assertEqual(t.destination89(),OmapSdMa.MCBSP_GUIDANCE)
        self.assertNotEqual(t.destination89(),OmapSdMa.MCBSP_TX)
