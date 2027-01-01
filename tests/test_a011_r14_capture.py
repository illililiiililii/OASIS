from types import SimpleNamespace
from unittest import TestCase
from gd13my_guest_audio import GuestAudioSettings,PcmCapture,GuestAudioOutput,OmapSdMa
from check_a011_r14_capture import RetiredMedia,ROOT,TAG,TUNER_CAPTURE_R14
from check_a011_r14_audio_tail import replay,read


class RetiredTest(TestCase):
    def test_timeout_is_final_and_never_overwrites_its_snapshot(self):
        from check89_fm import FM
        from check_a011_r14_capture import timeout_evidence
        self.assertFalse(timeout_evidence()['passed'])
        self.assertFalse(FM.launch_ready(SimpleNamespace(stop_reason='absent-initial-station'),None))

    def test_rejected_clock_stays_rejected(self):
        from check_a011_r14_capture import clock_evidence
        from check_a011_clock_return import elapsed
        with self.assertRaises(ValueError):elapsed(clock_evidence()['clock'])

    def make(self):
        sink=RetiredMedia(PcmCapture(ROOT/(TAG+TUNER_CAPTURE_R14)/'synthetic.wav'),
                          GuestAudioSettings(volume=.25,source='dma',capture_only=True,exact_capture=True))
        GuestAudioOutput.attach(sink,SimpleNamespace(dma=SimpleNamespace()),32768)
        sink.start()
        return sink

    def test_late_writer_retains_entire_period_even_for_silence(self):
        for tag in ('2225','2235'):
            s,bus,wav=read(tag)
            reference,_,_=replay(s,bus)
            sink=self.make()
            cursor=0
            for event in s['bus']['events']:
                if event[1] is None:
                    GuestAudioOutput.abort_mcbsp(sink,OmapSdMa.MCBSP_TX)
                else:
                    size=4*event[5]
                    GuestAudioOutput.push_mcbsp(sink,OmapSdMa.MCBSP_TX,bus[cursor:cursor+size])
                    sink.commit_half()
                    cursor+=size
            self.assertEqual(cursor,len(bus))
            self.assertEqual(b''.join(sink.retired),reference)
            self.assertEqual(sink.stats['reset_discard_bytes'],0)
            self.assertEqual(len(reference)-len(wav),9056 if tag=='2235' else 0)

    def test_actual_reset_is_still_counted(self):
        sink=self.make()
        GuestAudioOutput.push_mcbsp(sink,OmapSdMa.MCBSP_TX,bytes(8320))
        GuestAudioOutput.abort_mcbsp(sink,OmapSdMa.MCBSP_TX)
        self.assertGreater(sink.stats['reset_discard_bytes'],0)
        self.assertFalse(sink.retired)

    def test_no_other_source_or_overflow_allowed(self):
        sink=self.make()
        with self.assertRaises(ValueError):sink.push_mcbsp(OmapSdMa.MCBSP_GUIDANCE,bytes(8320))
        GuestAudioOutput.push_mcbsp(sink,OmapSdMa.MCBSP_TX,bytes(8320))
        sink.remaining_bytes=1
        with self.assertRaises(ValueError):sink.commit_half()
