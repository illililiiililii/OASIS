"""OASIS. Negative controls on synthetic, non-identifying timing only."""
import unittest
from feedback17 import groups, gesture
from phone17_report import COUNTERS, summarize, bench
from pathlib import Path
from tempfile import TemporaryDirectory


class Timing(unittest.TestCase):
    def test_split(self):
        trace=[(1,2,9,10),(3,4,8,10),(5,6,10,1),(7,8,11,16),(9,10,9,1)]
        self.assertEqual(list(groups(trace)),[(1,6),(7,8)])
        for bad in (trace[1:], trace[:1]+trace,[(1,0,11,10)],[(1,2,3,10)]):
            with self.assertRaises(ValueError):
                list(groups(bad))

    def test_release(self):
        trace=[dict(event='OASIS17 '+label+' sent',t=t)
               for label,t in [('DOWN',2.1),('UP',2.3)]]
        samples=[dict(groups=g,t=t) for g,t in [(9,1),(1,6)]]
        transport=[(2,2.1,9,12),(3,4,10,2)]
        def run(events,icons=samples):
            return gesture(events,icons,2,transport)
        self.assertEqual(run(trace)['messages_straddling_up'],1)
        self.assertEqual(run(trace)['change_ms'],4000)
        self.assertEqual(run(trace)['rx_span_sum_ms'],1000)
        for bad in (trace*2,trace[:1],trace+[dict(event='i30 CE projection yielded',t=5)]):
            self.assertIsNone(run(bad)['change_ms'])
        self.assertIsNone(run(trace,samples[:1])['change_ms'])
        with self.assertRaises(ValueError):
            run(trace,samples[::-1])

    def test_snapshot(self):
        with TemporaryDirectory() as tmp:
            folder=Path(tmp)
            for suf in ('boot16.jsonl','serial.log'):
                (folder/('a.'+suf)).touch()
            entry=b'OASIS17 RX 1.001 1.002 11 500\n'
            (folder/'a.usb-host.log').write_bytes(entry*2)
            self.assertEqual(bench(folder,entry)['protected_video_units'],1)
            self.assertEqual(bench(folder,b'')['protected_video_units'],0)
            self.assertEqual(bench(folder)['protected_video_units'],2)

    def test_partial(self):
        raw=[('123 '+key+' 3 5\r\n').encode() for key in COUNTERS]
        self.assertEqual(summarize(b''.join(raw))['intervals'],1)
        res=summarize(b''.join(raw[:-1]+raw))
        self.assertEqual((res['intervals'],res['incomplete']),(1,1))
        with self.assertRaises(ValueError):
            summarize(b''.join(raw[:2]+raw[1:]))


if __name__=='__main__':
    unittest.main()
