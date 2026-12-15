"""OASIS PC-only virtual AV contract. Does not drive a physical MICOM."""
from types import SimpleNamespace
import unittest
from operator import xor
from functools import reduce
from gd13my_mmio import MicomCdp
from media17_view import attach


class MediaModel(unittest.TestCase):
    def test_virtual_only(self):
        class Trial(MicomCdp):
            pass
        changes=[]
        attach(Trial,changes.append)
        trial=Trial(SimpleNamespace(input=bytearray()))
        stock=MicomCdp(SimpleNamespace(input=bytearray()))
        levels=trial.media_volume,trial.navigation_volume,trial.beep_enabled
        def send(model,n,arg):
            data=bytes([n,0xd0,2,0xa2,arg])
            for value in bytes([0x16])+data+bytes([reduce(xor,data)]):
                model.receive(value)
        send(stock,1,255)
        self.assertFalse(stock.media_muted)
        send(trial,1,255)
        send(trial,1,255)
        self.assertEqual(changes,[True])
        self.assertIn(bytes([0xd0,2,0xb2,0]),trial.uart.input)
        send(trial,2,255)
        self.assertEqual(changes,[True,False])
        self.assertIn(bytes([0xd0,2,0xb2,1]),trial.uart.input)
        self.assertEqual(levels,(trial.media_volume,trial.navigation_volume,trial.beep_enabled))


if __name__=='__main__':
    unittest.main()
