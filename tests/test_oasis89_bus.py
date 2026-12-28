"""A closed laboratory sink must never read guest DMA memory on its own."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from check89_guest import Transfers89, GuestAudioSettings
from gd13my_mmio import OmapSdMa


class Bus(TestCase):
    def test_tap_observes_only_transferred_halves(self):
        reads=[]
        def load(address,length):
            reads.append((address,length))
            return bytes([len(reads)])*length
        dma=OmapSdMa(None,None,(lambda a,n:True,load,None))
        guest=SimpleNamespace(dma=dma,clock_ticks=lambda:stamp)
        sink=Transfers89(None,GuestAudioSettings(volume=.25,source='dma',capture_only=True,exact_capture=True))
        sink.attach(guest,44100)
        base=dma.CHANNEL
        for field,value in ((0,0x1080),(0x10,2),(0x14,64),(0x18,1),(0x1c,256),(0x20,dma.MCBSP_TX)):
            dma.write(base+field,4,value)
        for stamp in (0,32,63,64):dma.service_playback(stamp)
        self.assertEqual(reads,[(256,128),(384,128)])
        self.assertEqual([e[:6] for e in sink.events89],[[32,32,base,256,0,32],[64,64,base,384,32,32]])
        dma.write(base,4,0x1080)
        for stamp in (71,104):dma.service_playback(stamp)
        dma.write(base,4,0)
        self.assertEqual(reads[-1],(256,128))
        self.assertEqual(sink.periods,[96,0])
        self.assertEqual(sink.events89[-1],[104,None])
        self.assertEqual(sink.stats['reset_discard_bytes'],4*(96*160//147))
        with TemporaryDirectory() as folder:
            path=Path(folder)
            sink.describe89(path)
            self.assertEqual((path/'bus44100.pcm').read_bytes(),bytes([1])*128+bytes([2])*128+bytes([3])*128)
            with self.assertRaises(FileExistsError):sink.describe89(path)
