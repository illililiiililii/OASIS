"""Historic Terra handoff validation, offline against the retained git object."""
import json
import unittest
import subprocess

from verify_terra14 import ROOT, REV, audit, load_logs


class Terra14(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if subprocess.run(['git', 'cat-file', '-e', REV+'^{commit}'], cwd=ROOT,
                          stderr=subprocess.DEVNULL).returncode:
            raise unittest.SkipTest('Fetch research/aa-pipeline-profiling for Terra raw evidence')
        cls.data = load_logs()

    def test_baseline(self):
        result = audit(self.data)
        self.assertEqual(len(result['runs']), 15)
        self.assertEqual(result['dsp_detail_guest_ms']['init_ioctl'], 1)
        self.assertEqual(sum(r['messages']-1 for r in result['trace_guest_ms']), 116)

    def test_reject_changed_evidence(self):
        substitutions = [
            ('-all-modes-v2.csv', '853.56', '853.55', 'CSV mismatch'),
            ('-planar1-field.log', 'video_mode 68', 'video_mode 83', 'Wrong route'),
            ('dspdetail1-field.log', 'init_ms_ok 1 0', 'init_ms_ok 1 1', 'DSP outcome'),
            ('dspfix1-field.log', 'vid_decode_try_ok 0', 'vid_decode_try_ok 1', 'Field mismatch'),
            ('trace1-field.log', 'trace_dropped 0', 'trace_dropped 1', 'dropped trace'),
            ('trace1-field.log', 'trace_assembly_begin 5 567180',
             'trace_assembly_begin 5 567105', 'overlapped'),
            ('trace1-field.log', '586096 video_focus', '583000 video_focus', 'Focus outside'),
            ('trace1-field.log', 'trace_ack_end 4 ', 'trace_ack_end 5 ', 'Duplicate event'),
        ]
        for key, before, after, reason in substitutions:
            with self.subTest(key=key, reason=reason):
                evidence = self.data.copy()
                self.assertIn(before, evidence[key])
                evidence[key] = evidence[key].replace(before, after, 1)
                with self.assertRaisesRegex(ValueError, reason):
                    audit(evidence)

    def test_reject_identical_but_wrong_stream(self):
        data = self.data.copy()
        for key in ('-nine-v2.json', '-gdi123.json', '-dsp123.json'):
            obj = json.loads(data[key])
            for row in obj['runs']:
                row['packets'][2]['sha256'] = '0'*64
            data[key] = json.dumps(obj)
        with self.assertRaisesRegex(ValueError, 'Packet content'):
            audit(data)


if __name__ == '__main__':
    unittest.main()
