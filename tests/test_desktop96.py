"""Exercise both PC desktop transfer choices with no USB or sound connection."""
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from oasis90_drive import desktop_video,planes_trial
from host92_video import VideoDevice
from planes96 import Planes,Planar,OUTPUT
from test_color92 import OUT
from test_host92 import ArmCodec,ARENA,INPUT,DATA,PLANES,av,decoder,packets,planar_bytes
from pc92_color import uyvy


class Profile(unittest.TestCase):
    def test_pack_is_explicit_and_fails_closed(self):
        lines=(Path(__file__).resolve().parents[1]/'OASIS90.cmd').read_text().splitlines()
        i=lines.index(':pack96')
        self.assertIn('if /i "%~1"=="bt-pack96" goto pack96',lines)
        self.assertEqual(lines[i+1:i+3],['set "OASIS_PC52_PLANES=pack96"','goto ahead96'])
        env=dict(OASIS_PC52_GUIDE='ahead96',OASIS_PC52_PRESENT='event',OASIS_PC52_PLANES='pack96')
        with patch.dict(os.environ,env,clear=True):
            self.assertTrue(planes_trial('bt-status'))
            for field,value in [('SCAN','worker95'),('REAR','media95'),('GUIDE','returned96'),
                                ('GUIDE','media96'),('PRESENT','')]:
                with patch.dict(os.environ,{'OASIS_PC52_'+field:value}):
                    self.assertRaises(ValueError,planes_trial,'bt-status')
            for edition in ['basic','live','bt-uyvy','reference','enhanced']:
                self.assertRaises(ValueError,planes_trial,edition)
        self.assertRaises(ValueError,desktop_video,None,None,True,False,None,pack=True)
        self.assertRaises(ValueError,desktop_video,None,None,False,True,None,pack=True)
        with patch('pack96_pc.BINARY',Path(__file__).resolve()),patch('pack96_pc.CDLL')as lib:
            from pack96_pc import load
            self.assertRaises(ValueError,load)
            lib.assert_not_called()

    def test_explicit_driver_and_no_mixed_trials(self):
        lines=(Path(__file__).resolve().parents[1]/'OASIS90.cmd').read_text().splitlines()
        self.assertLess(lines.index('set "OASIS_PC52_PLANES="'),lines.index('if /i "%~1"=="bt-planes96" goto planes96'))
        i=lines.index(':planes96')
        self.assertEqual(lines[i+1:i+3],['set "OASIS_PC52_PLANES=mf96"','goto ahead96'])
        env=dict(OASIS_PC52_PRESENT='event',OASIS_PC52_GUIDE='ahead96')
        with patch.dict(os.environ,env,clear=True):
            self.assertFalse(planes_trial('bt-status'))
            os.environ['OASIS_PC52_PLANES']='mf96'
            self.assertTrue(planes_trial('bt-status'))
            for other in ['bt-uyvy','bt-guide','live','enhanced','basic','reference']:
                self.assertRaises(ValueError,planes_trial,other)
            for name in ('SCAN','REAR','PRESENT','GUIDE','PLANES'):
                with patch.dict(os.environ,{'OASIS_PC52_'+name:'other'}):
                    self.assertRaises(ValueError,planes_trial,'bt-status')
        self.assertRaises(ValueError,desktop_video,None,None,False,True,None)


@unittest.skipUnless(sys.platform=='win32','desktop system copy')
class Desktop(ArmCodec,unittest.TestCase):
    color=packed=True

    def test_packed_sessions_with_interrupted_frame(self):
        for use in (False,True):
            self.host.dispose()
            self.host=desktop_video(self.guest,self.fixture,True,use,VideoDevice)
            try:
                for _ in range(2):
                    ref=decoder()
                    self.assertEqual(self.call('decoder_open'),0)
                    self.assertIs(type(self.host.codec),Planes if use else Planar)
                    for i,payload in enumerate(packets(31,30,4)):
                        self.cpu.mem_write(DATA,payload)
                        self.assertEqual(self.call('decoder_step',DATA,len(payload),PLANES),0)
                        frame,=ref.decode(av.Packet(payload))
                        expected=planar_bytes(frame)
                        self.assertEqual(self.cpu.mem_read(ARENA+INPUT,OUTPUT),expected)
                        if i==1:
                            continue
                        guard=b'\x5a'*16
                        self.cpu.mem_write(OUT-16,b'\x5a'*768032)
                        self.assertEqual(self.call('decoder_pack',OUT,768000,1600),1)
                        self.assertEqual(self.cpu.mem_read(OUT-16,768032),guard+uyvy(expected)+guard)
                    self.assertEqual(self.call('decoder_close'),0)
                    self.assertIsNone(self.host.owner)
                    self.assertIsNone(self.host.codec)
                self.assertEqual((self.host.opens,self.host.closes,self.host.colors),(2,2,6))
            finally:
                self.host.dispose()
            self.assertIsNone(self.host.hook)
