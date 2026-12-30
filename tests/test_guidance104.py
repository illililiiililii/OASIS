"""Isolated peer decision and credit pacing tests. No host USB access."""
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock,patch

from check104_external import Guidance,v
from check89_guest import Traced


class GuideOnly(TestCase):
    def setUp(self):
        p=self.p=Guidance.__new__(Guidance)
        p.acks=3
        p.mode='request'
        p.decisions=[]
        p.clock=Mock(return_value=15000)
        p.guide_session=45
        p.guide=b'local'
        p.guide_busy=p.pcm_stopped=p.quiescing=False
        p.guide_acks=0
        p.guided_at=[]
        p.due=None
        p.send=Mock()

    def decision(self,n):
        self.p.handle(SimpleNamespace(channel=0,code=19,payload=bytes([8,n,16,0])))

    def test_no_usb_media_even_before_start(self):
        with self.assertRaises(AssertionError):
            Guidance.send(self.p,7,channel=4)
        with self.assertRaises(AssertionError):
            self.p.handle(SimpleNamespace(channel=4,code=8))

    def test_refusal_never_starts_prompt(self):
        for d in (2,3,6):
            with self.assertRaises(AssertionError):
                self.decision(d)
        self.p.send.assert_not_called()
        self.assertEqual(self.p.mode,'request')

    def test_one_credit_and_elapsed_sample_time(self):
        self.decision(1)
        p=self.p
        p.send.assert_called_once_with(0x8001,bytes([8,45,16,0]),channel=6)
        p.pump_playback()
        self.assertEqual(len(p.guided_at),1)
        t=p.due
        p.clock.return_value=t
        p.pump_playback()
        self.assertEqual(len(p.guided_at),1)
        p.guide_busy=False
        p.guide_acks+=1
        p.clock.return_value=t-1
        p.pump_playback()
        self.assertEqual(len(p.guided_at),1)
        p.clock.return_value=t
        p.pump_playback()
        self.assertEqual(len(p.guided_at),2)
        self.assertEqual(t,15000+(v.GUEST_TICKS_PER_SECOND+49)//50)

    def test_tail_requires_new_solicited_grant(self):
        p=self.p
        p.mode='prompt'
        p.guide_busy=True
        p.guide_acks=11
        def acknowledged(m):
            p.guide_busy=False
            p.guide_acks+=1
        ack=SimpleNamespace(channel=6,code=0x8004,payload=bytes([8,45,16,1]))
        with patch.object(Traced,'handle',side_effect=acknowledged):
            p.handle(ack)
            self.assertEqual(p.mode,'tail')
            with self.assertRaises(AssertionError):
                p.handle(ack)
        p.pump_playback()
        p.send.assert_not_called()
        p.clock.return_value=p.due
        p.pump_playback()
        p.send.assert_called_once_with(18,bytes([8,1]))
        self.assertFalse(p.pcm_stopped)
        self.decision(6)
        self.assertTrue(p.pcm_stopped)
        self.assertFalse(p.evidence()['automatic_resume_tested'])
        with self.assertRaises(AssertionError):
            self.decision(6)


class Output104(TestCase):
    @staticmethod
    def samples(rate,hz,other=1):
        from array import array
        from math import sin,tau
        wave=[round(2200*sin(tau*i*hz/rate)) for i in range(rate//50)]
        return array('h',(x for a in wave for x in (a,a*other))).tobytes()

    def test_wave_and_dma(self):
        from check104_signal import tone
        for rate in (44100,48000):
            frame=self.samples(rate,1200)
            out=tone(bytes(len(frame))+frame*12,rate)
            self.assertEqual(out['hits20ms'],list(range(1,13)))

    def test_wrong_frequency_mono_phase_and_truncation(self):
        from check104_signal import tone
        for rate in (44100,48000):
            frame=self.samples(rate,1200)
            for raw in (bytes(len(frame)),frame[:-1],frame[:-4],frame+b'x',
                        self.samples(rate,400),self.samples(rate,800),
                        self.samples(rate,1200,0),self.samples(rate,1200,-1)):
                with self.assertRaises(AssertionError):
                    tone(raw,rate)


    def test_internal_silence_only(self):
        from check104_signal import tone
        frame=self.samples(48000,1200)
        mute=bytes(len(frame))
        self.assertEqual(tone(mute*9+frame+mute*3+frame+mute*12,48000)['internal_zero_frames'],2881)

    def test_control_never_qualifies_as_concurrent(self):
        from check104_external import NoConcurrentVideo,verify
        p=NoConcurrentVideo.__new__(NoConcurrentVideo)
        p.mode='done'
        p.guided_at=[[i,3] for i in range(12)]
        p.decisions=[['startup',6,0,0],['request',1,1,3],['rejoin',6,14,3]]
        s=dict(external=p.evidence(),tls=True,lcd=1,guide=12,endpoint=dict(pending=[]),
               frames=30,video=30,ack=[{}]*30,asc=False,audio_sent=0,advertised=[1,2,3,6],
               navi=dict(steady=True,events=[dict(name='home'),dict(name='projected')]),
               surfaces=[dict(ok=True)]*30,exit_seen=True,goodbye=True,stop='guest_stopped')
        verify(s,control=True)
        with self.assertRaises(AssertionError):
            verify(s)
        p.guided_at[5][1]=4
        with self.assertRaises(AssertionError):
            verify(s,control=True)

class Pending107(TestCase):
    def test_idle_in_only(self):
        from check104_external import Waiting
        from gd13my_musb import UsbTransferPending
        p=Waiting.__new__(Waiting)
        p.video_started=True
        p.outgoing=bytearray()
        with patch.object(Traced,'read',return_value=b'ok') as normal:
            with self.assertRaises(UsbTransferPending):
                p.read(0x81,512)
            normal.assert_not_called()
            self.assertEqual(p.read(0x81,0),b'ok')
            self.assertEqual(p.read(0x82,512),b'ok')
            p.video_started=False
            self.assertEqual(p.read(0x81,512),b'ok')
            p.video_started=True
            p.outgoing.extend(b'next')
            self.assertEqual(p.read(0x81,512),b'ok')
            self.assertEqual(p.idle_requests,1)
            self.assertEqual(normal.call_count,4)
