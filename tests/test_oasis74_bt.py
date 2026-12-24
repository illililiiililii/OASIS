"""No Windows or phone needed to verify the observer's video count."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from oasis74_bt import visible


class WindowsObserver(unittest.TestCase):
    def test_first_request_is_separate_from_repeated_local_replies(self):
        from oasis74_bt import touch_to_focus
        rows = [(0,0,2,1,0x8001,0), (10,0,76,1,0,512), (100,0,2,1,0x8001,0),
                (200,0,76,1,0,512), (300,0,1,3,0,64),
                (5000000100,0,1,0,18,4), (5001000100,0,2,0,19,6),
                (5002000100,0,1,0,18,4), (5005000100,0,2,0,19,6)]
        result, = touch_to_focus(iter(rows))
        self.assertEqual((result["first_ms"], result["reads"], result["video"]), (5000,1,1))
        self.assertEqual(result["replies"], [(6,1),(6,3)])
        with self.assertRaises(ValueError):
            touch_to_focus(rows[:-1])
        with self.assertRaises(ValueError):
            touch_to_focus(rows[1:])

    def test_usb_wait_and_ce_clock_are_not_the_focus_latency(self):
        from oasis74_bt import touch_to_focus
        rows = [(0,0,2,1,0x8001,0), (1000000,5,2,1,0x8001,0),
                (4000000,6,75,1,0,0), (5000000,6,77,1,0,0),
                (13000000,7,75,1,0,0), (15000000,9,76,1,0,37),
                (20000000,32773,1,0,18,4), (21000000,32774,2,0,19,6)]
        g, = touch_to_focus(rows)
        self.assertEqual([g[k] for k in ('first_ms','reads','errors','guest_ms','in_ms',
                                        'max_between_reads_ms','tail_size','tail_ms')],
                         [19,1,1,1000,3,8,37,5])
        with self.assertRaises(ValueError):
            touch_to_focus(rows[:3]+rows[4:])

    def test_counts_only_dsp_scanout_and_ignores_partial_tail(self):
        def start(decoder):
            return dict(event='start58', decoder=decoder)
        ack = dict(event='ack', lcd=dict(visible=True))
        rows = [ack, start('sw'), ack, start('dsp'), ack, dict(ack, lcd=dict(visible=False)),
                dict(event='stop-retired72'), start('sw'), ack, start('dsp'), ack]
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'events.jsonl'
            path.write_text(''.join(json.dumps(r)+'\n' for r in rows) + '{"event":')
            self.assertEqual(visible(path), 2)
            self.assertEqual(visible(path, 'sw'), 0)
            path.write_text(''.join(json.dumps(r)+'\n' for r in [
                start('sw'), dict(ack, event='sw58'), ack, start('dsp'), ack]))
            self.assertEqual(visible(path, 'sw'), 1)
            self.assertEqual(visible(path), 1)
