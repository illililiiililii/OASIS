"""Keep timer counts and endpoint PC distinct in PC research reports."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from oasis_calibration_stop_summary import summarize


class CalibrationStopSummary(unittest.TestCase):
    def test_reads_only_reported_counters_and_endpoint(self):
        fixture = {'rom_sha256': 'rom', 'stop': 'time_limit', 'fault': None, 'pc': '0x10',
                   'pc_module': {'name': 'kernel.dll'}, 'stop_context': {'clock_ticks': 11},
                   'timer': {'timer_hz': 32768}, 'timer_irqs': 4, 'idle_wakes': 5,
                   'mmio_devices': {'GPTIMER1': {'reads': 123, 'writes': 7}},
                   'touch': {'consumed': 70}, 'lcd_capture': {'boot': {'frames': 8}}}
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'run.json'
            path.write_text(json.dumps(fixture), encoding='utf8')
            result = summarize(path)
        self.assertEqual(result['gptimer1']['reads'], 123)
        self.assertEqual(result['pc'], '0x10')
        self.assertEqual(result['stop'], 'time_limit')
        self.assertNotIn('hotspot', result)


if __name__ == '__main__':
    unittest.main()
