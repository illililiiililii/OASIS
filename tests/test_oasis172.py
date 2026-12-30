"""Boundaries for closed PCM evidence and the opt-in ARM AAC build."""
from pathlib import Path
import struct
import unittest
from unittest.mock import patch
from build_oasis50_fixed import build
from check172_signal import silence
from check172_route import install
from oasis172_mdct import generate


class Controls(unittest.TestCase):
    def test_padding_and_single_channel(self):
        unknown=b'\0'*4
        left=struct.pack('<hh',-1,0)
        right=struct.pack('<hh',0,1)
        raw=unknown*900+left+right+unknown*441+right+unknown*1000
        self.assertEqual(silence(raw,44100),[(902,10)])
        self.assertEqual(silence(left+right+left,48000),[])
        self.assertEqual(silence(unknown*480,48000),[])
        with self.assertRaises(ValueError):
            silence(raw[:-1],44100)

    def test_no_device_or_unpinned_inputs(self):
        with self.assertRaises(ValueError):
            install(None,{})
        with self.assertRaises(ValueError):
            generate(Path(__file__),Path(__file__))
        with self.assertRaises(ValueError):
            build(None,None,rotations172=True)
        with self.assertRaises(ValueError):
            build(None,None,rotations172=True,sat84=True,pack79=True,bench86=object())

    def test_template_change(self):
        import oasis172_mdct as mdct
        with patch.object(mdct,'SEED',mdct.sha256(Path(__file__).read_bytes()).hexdigest()):
            with self.assertRaises(ValueError):
                generate(Path(__file__),Path(__file__))


if __name__=='__main__':
    unittest.main()
