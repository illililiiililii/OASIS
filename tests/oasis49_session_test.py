"""Clock and evidence boundaries for physical-phone summaries."""
import unittest
from oasis49_session import summarize


class Summary(unittest.TestCase):
    sample=b"""control directory live49-xyz
volatile candidate verified
PC McBSP clock 44100
AAP counters {'bound': True, 'counts': {}, 'recent': [], 'pending': None}
125 546 True {} ['discovery','scalar','frame'] idr 0 0
operator arm 600
rear 1 768
AAP counters {'bound': True, 'counts': {'music_data': 2, 'wave_nonzero': 1}, 'recent': [], 'pending': None}
clear 1 99072
operator screen 99074
135 100000 True {} ['discovery','scalar','frame','release'] idr 0 0
AAP counters {'bound': True, 'counts': {'music_data': 3, 'other': 9}, 'recent': [], 'pending': {'end':'open','guest_ticks':1,'host_ms':2,'music_packets':1,'music_bytes':8192}}
final True True False True
"""

    def test_incomplete(self):
        for marker in (b'control directory',b'volatile candidate verified',b'PC McBSP clock',b'final True'):
            with self.assertRaises(ValueError):summarize(self.sample.replace(marker,b'-'))

    def test_preemption_stops_comparison_window(self):
        interval=b"""AAP counters {'bound':True,'counts':{'music_data':1,'video_data':11,'wave_nonzero':1}}
126 600 True {'read_calls':2} [] idr 0 0
AAP counters {'bound':True,'counts':{'music_data':3,'video_data':11,'wave_nonzero':5}}
127 700 True {'read_calls':8} [] idr 0 0
"""
        result=summarize(self.sample.replace(b'operator arm',interval+b'operator arm'))
        window=result['active_window']
        self.assertEqual((window['reads'],window['wave_nonzero'],window['guest_ticks']),(6,4,100))
        self.assertEqual(window['video_data'],0)
        self.assertEqual(window['music_data'],2)
        self.assertNotIn('music_ack_sent',window)
        measured=interval.replace(b"'music_data':",b"'video_ack_sent':12,'music_ack_sent':")
        measured=measured.replace(b"'video_data':",b"'music_data':3,'video_data':")
        window=summarize(self.sample.replace(b'operator arm',measured+b'operator arm'))['active_window']
        self.assertEqual((window['video_ack_sent'],window['music_ack_sent']),(0,2))

    def test_progress_requires_fresh_post_clear_sample(self):
        row=b"AAP counters {'bound':True,'counts':{'video_stop':1,'video_codec':2,'video_data':9,'video_ack_sent':10}}\n"
        for at,expected in ((b'clear 1',False),(b'135 100000',True)):
            raw=self.sample.replace(at,row+at)
            cycle=summarize(raw)['rear'][0]
            self.assertEqual('post_clear_progress' in cycle,expected)
        self.assertEqual(cycle['post_clear_progress']['sample_tick'],100000)
        for missing in (b'video_stop',b'video_codec',b'video_data',b'video_ack_sent'):
            self.assertNotIn('post_clear_progress',summarize(raw.replace(missing,b'other'))['rear'][0])
        with self.assertRaises(ValueError):
            summarize(raw.replace(b'clear 1 99072',b'clear 1 200'))

    def test_separate_rear_and_exit(self):
        result=summarize(self.sample)
        self.assertEqual(result['rear'][0]['at_request']['music_data'],2)
        self.assertEqual(result['totals'],dict(music_data=3))
        self.assertEqual(result['loss_intervals'][0]['end'],'open')
        self.assertEqual(result['actions'],[['arm',600]])
        self.assertNotIn('goodbye',result['first_sample_wall_s_guest_tick'])
        self.assertEqual(summarize(self.sample.replace(b'live49',b'live48'))['profile'],'pc4')


if __name__=='__main__':unittest.main()
