"""Negative controls for the PC reverse handoff classifier. No guest."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
from oasis_preempt24 import audit, BLACK_RGB, SUPPRESSED

FIELD = b"""1 video_focus 1 1
2 video_focus 2 1
6 video_focus 1 1
7 perf_ms_frames 8 3
7 display_dropped_suppressed 0 1
7 ddraw_submit_ok 3 3
7 bgra_gdi_ms 0 0
7 vid_return_ok_unknown 1 0
7 vid_fail_sw_pictures 0 0
"""


class Preempt(unittest.TestCase):
    def setUp(self):
        self.row = dict(ack=3,reverse_active=True,ticks=3,planes=[],rgb=BLACK_RGB,
                        camera_number=None,rear_frames=0,
                        lcd=dict(status='captured',width=800,height=480,uniform=True))
        self.info = dict(independent_dsp=True,released=True,tls=True,sent=4,acks=4,uart_acks=4,
                         irq26=5,received=5,acknowledged=5,transactions=[0]*5,
                         observations=[{}, {}, self.row, dict(ticks=7)],
                         pictures=[dict(output_pa=0,packed_sha256='AA',token_pa=768000+32*(i%2),
                                        submit=1,reply=2) for i in range(5)],
                         reverse=dict(events=[dict(acks=2,tick=1,event='queued',camera_frames=0),
                                   dict(tick=4,event='camera-visible'),dict(tick=5),
                                   dict(tick=6),dict(tick=7)]))

    def test_transition_classes(self):
        self.assertEqual(audit(self.info,FIELD,SUPPRESSED,3),'blank-before-camera')
        self.row.update(camera_number=0,rear_frames=1,rgb='camera')
        self.assertEqual(audit(self.info,FIELD,SUPPRESSED,3),'camera')

    def test_not_suppressed(self):
        field = FIELD.replace(b'0 1\n7 ddraw_submit_ok 3 3',b'0 0\n7 ddraw_submit_ok 4 4')
        self.assertIsNone(audit(self.info,field.replace(b'frames 8 3',b'frames 8 4'),b'',3))

    def test_bad_accounting(self):
        for f,u in [(FIELD,b''),(FIELD,SUPPRESSED*2),
                    (FIELD.replace(b'0 1\n7 ddraw',b'1 0\n7 ddraw'),SUPPRESSED),
                    (FIELD.replace(b'gdi_ms 0 0',b'gdi_ms 529 0'),SUPPRESSED),
                    (FIELD.replace(b'unknown 1 0',b'unknown 0 1'),SUPPRESSED)]:
            with self.assertRaises(ValueError):
                audit(self.info,f,u,3)

    def test_wrong_plane_or_transition(self):
        for fields in [dict(planes=[dict(uyvy='AA')]),dict(ticks=6),dict(rgb='other'),
                       dict(rear_frames=1),dict(reverse_active=False)]:
            self.info['observations'][2] = dict(self.row,**fields)
            with self.assertRaises(ValueError):
                audit(self.info,FIELD,SUPPRESSED,3)

    def test_retained_or_early_lease(self):
        for fields in [dict(token_pa=768032),dict(reply=1)]:
            self.info['pictures'][0].update(token_pa=768000,reply=2)
            self.info['pictures'][0].update(fields)
            with self.assertRaises(ValueError):
                audit(self.info,FIELD,SUPPRESSED,3)


if __name__=='__main__':
    unittest.main()
