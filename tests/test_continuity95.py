"""Use synthetic flags, DMA samples and local counters. Do not open WaveOut."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from check95_continuity import continuity,measured
from gd13my_guest_audio import GuestAudioOutput,GuestAudioSettings
from gd13my_mmio import OmapSdMa
from oasis90_fast import Live


class Continuity(unittest.TestCase):
    def test_intervals_do_not_include_outer_idle_or_unobserved_times(self):
        bits=[0,4,5,2,6,2,0,2,6,2,0,0,5]
        flags=list(measured([dict(begin=3.,spacing_us=[10000]*(len(bits)-1),states=bits)]))
        info=continuity(flags)
        self.assertEqual(info['reads'],7)
        self.assertEqual(info['endpoint'],2)
        self.assertEqual(info['ce'],6)
        self.assertEqual(info['longest'],dict(span_ms=40,absent=3,absent_span_ms=20,
                                              ce_only=2,max_poll_ms=10))
        self.assertEqual(info['gaps_over_100ms'],0)
        self.assertEqual(info['overlap_by_sample_offset'][6],2)
        # A late poll alone must never generate an observed absence.
        self.assertEqual(continuity([(0,6),(200000,6)])['gaps'],0)

    def test_require_a_contiguous_ce_phase_without_bt(self):
        for samples in ([],[(1,6),(1,6)],[(1,6),(2,7)],[(1,6),(2,1),(3,6)],
                        [(0,5),(1,5)],[(1,2),(2,6)]):
            with self.assertRaises(ValueError):
                continuity(samples)

    @patch('oasis90_fast.metric')
    def test_mixer_counts_are_private_to_the_trial_and_do_not_repeat(self,metric):
        guest=Live()
        guest.boot_started=10
        self.assertFalse(guest.observe_wave95)
        sink=GuestAudioOutput(None,GuestAudioSettings(source='dma'))
        sink.attach(SimpleNamespace(dma=SimpleNamespace(playback_halves=0,playback_transfers=0)),32768)
        sink.push_mcbsp(OmapSdMa.MCBSP_TX,bytes(8320))
        blocks=[]
        while (chunk:=sink.take_block()) is not None:
            blocks.append(chunk)
        self.assertEqual(blocks,[bytes(3840)]*3)
        report=sink.snapshot()
        self.assertEqual(report['source_span_frames'],2080*48000//44100)
        frames=report['source_span_frames']
        self.assertEqual(report['padded_frames'],3*960-frames)
        guest.measure_wave95(20,report)
        guest.measure_wave95(25,report)
        metric.assert_called_once_with('wave95',10,8320,0,1,frames,1,2880-frames,0,0,0,0,0)
        guest.measure_wave95(30,{**report,'host_blocks':3})
        self.assertEqual(metric.call_count,2)
        self.assertIsNone(Live().previous_wave95)


if __name__=='__main__':
    unittest.main()
