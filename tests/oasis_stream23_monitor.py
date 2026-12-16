"""Test PC operator stop without USB, images or a guest."""
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic
from types import SimpleNamespace as NS
from unittest.mock import patch
import unittest
import psutil
import oasis_live_phone as live


class Monitor(unittest.TestCase):
    def simulate(self, stop, fenced=True):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            if stop:
                (folder/'STOP').touch()
            pic = dict(seq=1, fenced=fenced, status=0, outside=False, missing=0,
                       submit=1, reply=2, irq_ack=3, released=4, size=1, consumed=1,
                       packed_sha256='surface', black=False, output_pa=0, host_dsp_ns=5)
            reasons = []
            m = NS(acks=0, verified=0, observed=0, authenticated=True, previous_ack_tick=0,
                   last_progress=monotonic(), first=None, options=NS(pictures=[pic]),
                   args=NS(output=folder, frames=8, soak_seconds=7200),
                   process=psutil.Process(), record=lambda *args, **kwargs: None,
                   clock_ticks=lambda: 5, stop_trial=reasons.append)
            with patch.object(live, 'screen', return_value=dict(visible=True, vid=2)), \
                    patch.object(live.v, 'sample_free_pages', return_value={}):
                live.Run.sample(m)
            return reasons

    def test_contiguous_and_padded_plane(self):
        packed = bytes(range(256))*3000
        rgb = bytes(1152000)
        display = NS(capture_rgb=lambda *_: (dict(width=800, height=480, uyvy_planes=1), rgb),
                     uyvy=[None, True])
        for stride in (1600, 1632):
            data = bytearray(b''.join(packed[i:i+1600]+b'x'*(stride-1600)
                                      for i in range(0,len(packed),1600)))
            machine = NS(display=display, contains_ram=None, cpu=NS(mem_read=lambda *_: data),
                         reference_display=NS(convert_uyvy=lambda pixels, *_: rgb if pixels==packed else b''))
            layout = (0,0,0,800,480,800,480,stride,len(data))
            with patch.object(live, 'uyvy_layout', side_effect=[None,layout]):
                result = live.screen(machine, dict(packed_sha256=live.sha(packed)))
            self.assertTrue(result['visible'])
            self.assertEqual(result['vid'],2)

    def test_stop(self):
        self.assertEqual(self.simulate(True), ['operator stop'])

    def test_keep_running(self):
        self.assertEqual(self.simulate(False), [])

    def test_failure_precedes_stop(self):
        self.assertEqual(self.simulate(True, False), ['unverified DSP or scanout'])


if __name__ == '__main__':
    unittest.main()
