"""Execute the CE Annex-B gate as ARM, and test PC evidence boundaries."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import struct
import subprocess
import unittest
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3,
                               UC_ARM_REG_SP, UC_ARM_REG_LR)
from oasis50_audio import Wire
from oasis58_live import watch_tx, Fusion
from types import SimpleNamespace
from unittest.mock import Mock, patch
from oasis57_guest import Interruptions

ROOT = Path(__file__).resolve().parents[1]
S = bytes.fromhex("000000016742")
P = bytes.fromhex("00000168aa")
I = bytes.fromhex("00000165bb")
DELTA = bytes.fromhex("00000141ff")


class DisplayTrace(unittest.TestCase):
    def test_primary_is_never_an_accepted_sw_picture(self):
        for owner, trace, digest, expected in [('fm',True,'old',1),('fm',False,'old',0),
                                               ('return',True,'old',0),('rear',True,'new',0)]:
            trial=SimpleNamespace(uart=SimpleNamespace(output=b'F58 D start FF10: DD accepted I420 F58 D frame'),
                starts=1,options=SimpleNamespace(pictures=[]),observed=0,frames58=0,acks=0,
                args=SimpleNamespace(trace_primary61=trace),authenticated=True,phase57=owner,
                mode58='sw',sw58=4,unresolved57=0,primary61='old',verified=8,
                record=Mock(),stop_trial=Mock(),clock_ticks=lambda:12)
            with patch('oasis58_live.screen',return_value=dict(overlays=0,visible=False,lcd_rgb=digest)):
                Fusion.sample(trial)
            self.assertEqual((trial.unresolved57,trial.verified,trial.sw58),(expected,8,4))
            self.assertEqual(trial.stop_trial.call_count,1-expected)


class TestJoin(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as d:
            f = Path(d)/'gate.bin'
            cc = os.environ['GD13MY_HOME_CC']
            subprocess.run([cc,'-march=armv4t','-marm','-Os','-nostdlib','-ffreestanding',
                            '-Wl,-Ttext=0x10000,-e,gate',
                            '-x','c','-','-o',str(f)], cwd=ROOT,check=True,
                           input=b'#include "src/ce/experiments/decoder58.h"\n'
                                 b'int gate(unsigned*a,unsigned*b,unsigned char*c,unsigned d)'
                                 b'{return admit58(a,b,c,d);}\n')
            tool = Path(cc).with_name('arm-none-eabi-objcopy.exe')
            subprocess.run([tool,'-O','binary','-j','.text',str(f),str(f.with_suffix('.raw'))],check=True)
            cls.code = f.with_suffix('.raw').read_bytes()

    def setUp(self):
        self.cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        self.cpu.mem_map(0x10000,0x4000)
        self.cpu.mem_write(0x10000,self.code)

    def feed(self, au):
        c = self.cpu
        # Trailing byte adjacent to unmapped RAM to catch out-of-bounds reads.
        p = 0x14000-len(au)
        if au:
            c.mem_write(p,au)
        for r,v in zip((UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,
                        UC_ARM_REG_SP,UC_ARM_REG_LR),(0x11000,0x11004,p,len(au),0x13000,0x10800)):
            c.reg_write(r,v)
        c.emu_start(0x10000,0x10800,count=10000)
        return (c.reg_read(UC_ARM_REG_R0),*struct.unpack('<II',c.mem_read(0x11000,8)))

    def test_reordered_start(self):
        self.assertEqual(self.feed(I),(0,0,0))
        self.assertEqual(self.feed(S),(1,1,0))
        self.assertEqual(self.feed(I),(0,1,0))
        self.assertEqual(self.feed(P),(1,3,0))
        self.assertEqual(self.feed(DELTA),(0,3,0))
        self.assertEqual(self.feed(I),(1,3,1))
        self.assertEqual(self.feed(DELTA),(1,3,1))

    def test_in_band(self):
        self.assertEqual(self.feed(S+P+I)[::2],(1,1))

    def test_no_stale_config(self):
        for bad in [S+P+DELTA, S+P+bytes.fromhex('000001e5ff'), I, *[I[:i] for i in range(len(I))]]:
            self.assertEqual(self.feed(bad),(0,0,0))

    def test_usb_fragments(self):
        w = Wire()
        for x in bytes.fromhex('03090002000000036162040b000163030a0001'):
            w.feed(bytes([x]))
        self.assertEqual((w.counts[3],w.counts[4],w.left),(0,1,1))
        self.assertEqual(w.open_channels,{3})
        self.assertEqual(w.fragments[3],2)
        w.feed(b'd')
        self.assertFalse(w.open_channels)
        self.assertEqual((w.counts[3],w.left,w.failed),(1,0,False))


class TestEvidence(unittest.TestCase):
    def test_partial_write(self):
        port = SimpleNamespace(backend=SimpleNamespace(invoke=lambda fn,ep,payload:len(payload)-1))
        def write():
            raise AssertionError("passive observer only")
        tx = watch_tx(port)
        self.assertEqual(port.backend.invoke(write,1,bytes.fromhex('030b0001aabb')),5)
        self.assertEqual((tx.counts[3],tx.failed,tx.left),(1,False,0))

    def test_exact_prior_scanout_only(self):
        pic = dict(submit=4,reply=4,irq_ack=5,released=6,seq=2,fenced=True,status=0,
                   missing=0,outside=0,consumed=54,size=54)
        lcd = dict(visible=False,overlays=1,vid=2,plane_sha256='previous',lcd_rgb='verified')
        for key,bad in ((None,None),('lcd_rgb','other'),('vid',1),('plane_sha256','other')):
            run = SimpleNamespace(phase57='rear',authenticated=True,observed=1,
                options=SimpleNamespace(pictures=[{},pic]),clock_ticks=lambda:7,
                previous_ack_tick=3,stream_base=0,prior_plane57='previous',prior_rgb58='verified',
                acks=1,verified=1,record=Mock())
            with patch('oasis57_guest.screen',return_value={**lcd,key:bad}):
                self.assertEqual(Interruptions.transition57(run),key is None)
                self.assertEqual(run.verified,1)
                self.assertEqual(run.observed,1+int(key is None))


class SourceReplay(unittest.TestCase):
    def test_both_reverse_intervals_must_have_changing_frames(self):
        from oasis58_source import PLAN, READY, SourceTrial, SafetyMixin
        for passes in (True,False):
            trial = SourceTrial(0)
            m = SimpleNamespace(save=Mock(),micom=SimpleNamespace(uart=SimpleNamespace(input=b'')),
                                rear_camera=SimpleNamespace(frames=0),clock_ticks=Mock())
            for tick,command in PLAN:
                m.clock_ticks.return_value=tick-READY
                with patch.object(SafetyMixin,'safety_number',return_value=None):
                    self.assertEqual(trial.step(m),command.split())
                if command=='rear':
                    for frame in (1,2):
                        m.clock_ticks.return_value+=4500
                        value=frame if passes or len(trial.cameras)==1 else 1
                        with patch.object(SafetyMixin,'safety_number',return_value=value):
                            self.assertIsNone(trial.step(m))
            self.assertEqual(m.replay_ok58,passes)


class MusicWindow(unittest.TestCase):
    def test_dmb_reference_excludes_clock_only(self):
        from PIL import Image
        from oasis58_live import Fusion
        base=ROOT/'docs/research/gd13my-hardware-acceleration/oasis58'
        with Image.open(base/'dmb56.png') as lcd:
            rgb=bytearray(lcd.tobytes())
        self.assertTrue(Fusion.stock_dmb58(rgb))
        rgb[0]^=1
        self.assertTrue(Fusion.stock_dmb58(rgb))
        rgb[-1]^=1
        self.assertFalse(Fusion.stock_dmb58(rgb))
        self.assertFalse(Fusion.stock_dmb58(rgb[:-1]))

    def test_assisted_cycle_is_not_automatic(self):
        import json
        from oasis58_review import scanout_runs
        event = dict(event='sw58',lcd={'visible':True})
        start = dict(event='start58',decoder='sw')
        runs = scanout_runs([start,event,event,event,start,event])
        self.assertEqual([r['shown'] for r in runs],[3,1])
        with self.assertRaises(ValueError):
            scanout_runs([dict(start,decoder='dsp'),event])
        data=json.loads((ROOT/'docs/research/gd13my-hardware-acceleration/oasis58/results.json').read_text())
        j=next(r for r in data if r['trial']=='traceJ')
        self.assertEqual(j['shown'], [9,3,3,3,1])
        self.assertIs(j['music_cycle'],False)

    def test_unrecognized_stock_content(self):
        from oasis58_review import primary_only
        layers = dict(event='layers',ticks=39,pictures=10,lcd='a',primary='a')
        frame = dict(event='unverified-transition',seq=8,owner='fm',ticks=39,pictures=10,planes=0)
        self.assertTrue(primary_only([layers,frame])[0]['primary_only'])
        for change in (dict(lcd='b'),dict(primary=None),dict(ticks=38),dict(pictures=9)):
            self.assertFalse(primary_only([{**layers,**change},frame])[0]['primary_only'])
        self.assertFalse(primary_only([layers,dict(frame,planes=1)])[0]['primary_only'])

    def test_restart_requires_new_audio(self):
        from collections import Counter
        from oasis58_live import music_window
        c = Counter(music_start=1,lc_frames=300,wave_nonzero=290)
        window,ready = music_window(c,None,32)
        self.assertFalse(ready)
        for event in ('full_loss','music_stop','music_start','lc_rejoin'):
            c.update({event:1, 'lc_frames':40,'wave_nonzero':5})
            window,ready = music_window(c,window,32)
            self.assertFalse(ready)
        c.update(lc_frames=32)
        self.assertFalse(music_window(c,window,32)[1])
        c.update(wave_nonzero=1)
        self.assertTrue(music_window(c,window,32)[1])
        c.update(music_ack_failed=1)
        self.assertFalse(music_window(c,window,32)[1])


if __name__=='__main__':
    unittest.main()
