"""R14 field reports remain HOLD, including perfect synthetic visits."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from oasis92_inventory import enhanced
from oasis92_visit import PHASE, hardware, performance, projection, review
from test_oasis86_visit import fixture
from test_oasis86_bench import LOG as AAC
from summarize_gd13my_field_log import SAMPLE_EVENTS


def gate(phase):
    if PHASE[phase] == 'stock_app':
        return fixture(phase)
    with patch('test_oasis86_visit.baseline', return_value={'a009_app': enhanced()}):
        return fixture(phase)


class Review(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def pair(self, name, raw, filename='gate0_probe.log'):
        for side in ('A', 'B'):
            folder = self.root/name/side
            folder.mkdir(parents=True, exist_ok=True)
            (folder/filename).write_bytes(raw)

    def test_chain(self):
        for hour, phase in enumerate(PHASE, 1):
            self.pair(phase, gate(phase).replace(b'hour=1 ', ('hour=%d ' % hour).encode()))
        data = review(self.root)
        self.assertEqual(data['installation'], 'HOLD')
        self.assertEqual(data['inputs']['chain']['inventory_history'], list(PHASE))
        self.assertEqual([data['inputs'][k]['verified']['files'] for k in PHASE], [119,125,125,119])
        self.assertIn('return-post:worksheet_unconfirmed', data['issues'])
        self.assertEqual(data['restored_space_delta_bytes']['free'], 0)

    def test_wrong_edition_or_tampered(self):
        phase = 'install-post'
        good = gate(phase)
        digest = next(iter(enhanced().values()))['sha256'].encode()
        for raw in (fixture(phase), gate('return-post'), good.replace(digest, b'0'*64),
                    good.replace(b'END OK', b'END PARTIAL')):
            self.pair(phase, raw)
            self.assertIn(phase+':incomplete_or_wrong_phase_inventory', review(self.root)['issues'])

    def test_restored_space_without_middle_visits(self):
        self.pair('install-pre', gate('install-pre'))
        self.pair('return-post', gate('return-post').replace(b'67108864', b'67108352'))
        data = review(self.root)
        self.assertEqual(data['restored_space_delta_bytes']['free'], -512)
        self.assertIn('restored_space_changed', data['issues'])

    def test_media_stop(self):
        raw = b'OASIS43 gate0_probe NEW\r\nBEGIN gate0_probe tick=7\r\nFAIL install.a_present tick=8\r\n'
        self.pair('install-pre', raw)
        self.assertIn('install-pre:install_marker_present_or_unknown', review(self.root)['issues'])

    def test_mixed_copies_and_independent_logs(self):
        self.pair('install-pre', gate('install-pre'))
        (self.root/'install-pre/B/gate0_probe.log').write_bytes(b'stale')
        self.pair('AAC', AAC, 'aac_decode_bench.log')
        data = review(self.root)
        self.assertIn('install-pre:invalid_or_different_copies', data['issues'])
        self.assertIn('AAC:timer_unconfirmed', data['issues'])
        self.assertEqual(data['inputs']['AAC']['RAW']['mean_ms'], 10)
        (self.root/'AAC/B/aac_decode_bench.log').write_bytes(AAC[:-2])
        self.assertNotIn('AAC', review(self.root)['inputs'])

    def test_operator_trace(self):
        first = b'AA90 attach\nR14 phone version reply\nAA90 tls\nAA90 request\nAA90 auth\n'
        rest = b'AA90 resume\npictures91 10.1 0 0\nAA90 frame\nAA90 frame\nAA90 goodbye\n'
        for gap in (b'AA90 attach\n', b'AA90 release\n', b'phone92 claimed\n', b'AA90 rejected\n'):
            self.assertFalse(projection(first+gap+rest)['first_frame_sessions'])
        x = projection((first+rest)*2+b'AA90 sensitive_value\n')
        self.assertEqual(x['first_frame_sessions'], 2)
        self.assertEqual(x['ordered_counts']['reply_after_frame'], 2)
        self.assertIsNone(x['receiver_fps'])
        self.assertNotIn('sensitive_value', json.dumps(x))

    def test_clock_hint_only(self):
        row = hardware(b'REG System\\Platform CPUName=OMAP3530 ~MHz=600 Other=private\nTIMER qpc_hz=32768')
        self.assertEqual(row['reported_mhz'], [600])
        self.assertFalse(row['exact_soc_confirmed'])
        self.assertNotIn('private', json.dumps(row))
        self.assertEqual(hardware(b'TIMER qpc_hz=32768')['reported_mhz'], [])

    def test_runtime_log(self):
        raw = ''.join(f'1 {event} 1000 15\n' for event in SAMPLE_EVENTS).encode()
        self.assertEqual(performance(raw)['fps'], 15)
        for broken in (raw[:-1], raw+b'2 perf_ms_frames 1 10\n',raw+raw.replace(b'1 ', b'0 ')):
            with self.assertRaises(ValueError):
                performance(broken)

    def test_interval_and_usb_detail(self):
        from gd13my_field_accel_log import STAGES
        def sample(t, frames, ram):
            rows = [(1000,frames),(7,90),(0,0),(100,ram),(5000,4000)]
            block = ''.join(f'{t} {k} {a} {b}\n' for k,(a,b) in zip(SAMPLE_EVENTS,rows))
            return (block+''.join(f'{t} {k} 2 1000\n' for k in sorted(STAGES))).encode()
        raw = sample(1000,0,1500)+sample(2000,0,1400)+sample(3000,9,1240)
        result = performance(raw+b'3000 usb_deadline 4 1\n')
        self.assertEqual(result['ram_free_change'],-260)
        self.assertEqual(result['zero_picture_window_ms'],2000)
        self.assertIsNone(result['exact_max_frame_gap_ms'])
        self.assertEqual(result['usb_events'],{'usb_deadline':1})
        self.assertEqual(result['observed_rx_mbps'],0.008)
        with self.assertRaises(ValueError):
            performance(raw.replace(b'1000 decode_calls',b'1001 decode_calls'))
        with self.assertRaises(ValueError):
            performance(raw+b'3000 ram_total_va_free 5000 4000\n')

    def test_collect_without_binary_or_overwrite(self):
        from oasis92_collect import collect
        for side in ('A','B'):
            folder = self.root/'incoming'/'AAC'/side/'OASIS43'
            folder.mkdir(parents=True)
            (folder/'aac_decode_bench.log').write_bytes(AAC)
            (folder/'other.exe').write_bytes(b'ignored')
        self.assertEqual(collect(self.root,'AAC'),len(AAC))
        self.assertEqual(len(list((self.root/'AAC'/'A').iterdir())),1)
        with self.assertRaises(FileExistsError):
            collect(self.root,'AAC')
        self.assertIn('AAC',review(self.root)['inputs'])

    def test_collect_rejects_changed_read(self):
        from oasis92_collect import collect
        for side in ('A','B'):
            folder = self.root/'incoming'/'AAC'/side/'OASIS43'
            folder.mkdir(parents=True)
            (folder/'aac_decode_bench.log').write_bytes(AAC+(b' ' if side=='A' else b''))
        with self.assertRaises(ValueError):
            collect(self.root,'AAC')
        self.assertFalse((self.root/'AAC').exists())

    def test_same_capture_for_history_and_view(self):
        import oasis92_visit as visit
        for hour, phase in enumerate(PHASE, 1):
            self.pair(phase, gate(phase).replace(b'hour=1 ', ('hour=%d ' % hour).encode()))
        with patch.object(visit,'snapshot', wraps=visit.snapshot) as captures:
            out = review(self.root)
        self.assertEqual(captures.call_count, 4)
        self.assertIn('G2 설치 후   APP 125개 대조', visit.brief(out))
        self.assertIn('실기 설치 보류', visit.brief(out))

    def test_mixed_sessions_not_averaged(self):
        raw = ''.join(f'1 {event} 1000 15\n' for event in SAMPLE_EVENTS).encode()
        with self.assertRaises(ValueError):
            performance(b'1 video_mode 83 0\n'+raw+b'2 video_mode 83 0\n')
