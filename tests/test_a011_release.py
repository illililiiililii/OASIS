"""No media. A recorded event sequence is used only for test data shape."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from check_a011_pair import R12,R13
from check_a011_cycle import verify_release,R5,R6,R7,R8,R9,R10


class Release(unittest.TestCase):
    def test_only_matching_complete_receipt(self):
        src=Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration'
        sample=json.loads((src/'oasis89/release-enhanced.json').read_bytes())
        trace=sample['trace']
        # Synthetic counts. No claim that these are actual A011 writes.
        events=sample['events']
        first=next(iter(events))
        counts={'i30aa.exe':32,'i30ddraw.dll':15,'i30nav.dll':63,
                'i30usb.dll':493,'i30sf9.dll':3346,'i30lc50.dll':1767}
        for name,row in events.items():
            row['clusters']=counts[name.split('/')[-1]]
        good=dict(until=sample['until'],events=events)
        with TemporaryDirectory() as root:
            path=Path(root).resolve()/'release.json'
            def put(doc):
                path.write_text(json.dumps(doc,sort_keys=True),encoding='ascii')
            put(good)
            verify_release(path,sample,trace)
            with self.assertRaisesRegex(ValueError,'incomplete'):
                verify_release(path,sample,trace,R6)
            enlarged=deepcopy(good)
            enlarged['events']['/application/navi/i30nav.dll']['clusters']+=2
            put(enlarged)
            revised=dict(enlarged,trace=trace)
            verify_release(path,revised,trace,R6)
            current=deepcopy(enlarged)
            current['events']['/application/navi/i30usb.dll']['clusters']+=1
            put(current)
            verify_release(path,dict(current,trace=trace),trace,R7)
            with self.assertRaisesRegex(ValueError,'incomplete'):
                verify_release(path,dict(current,trace=trace),trace,R6)
            newest=deepcopy(current)
            newest['events']['/application/navi/i30usb.dll']['clusters']+=1
            put(newest)
            verify_release(path,dict(newest,trace=trace),trace,R8)
            verify_release(path,dict(newest,trace=trace),trace,R9)
            with self.assertRaisesRegex(ValueError,'incomplete'):
                verify_release(path,dict(newest,trace=trace),trace,R7)
            with self.assertRaisesRegex(ValueError,'incomplete'):
                verify_release(path,dict(newest,trace=trace),trace,R10)
            paired=deepcopy(newest)
            paired['events']['/application/navi/i30usb.dll']['clusters']+=2
            paired['events']['/application/navi/i30nav.dll']['clusters']+=1
            put(paired)
            verify_release(path,dict(paired,trace=trace),trace,R10)
            with self.assertRaisesRegex(ValueError,'incomplete'):
                verify_release(path,dict(paired,trace=trace),trace,R9)
            verify_release(path,dict(paired,trace=trace),trace,R12)
            with self.assertRaisesRegex(ValueError,'incomplete'):
                verify_release(path,dict(paired,trace=trace),trace,R13)
            version_event=deepcopy(paired)
            version_event['events']['/application/navi/i30usb.dll']['clusters']+=1
            put(version_event)
            verify_release(path,dict(version_event,trace=trace),trace,R13)
            with self.assertRaisesRegex(ValueError,'incomplete'):
                verify_release(path,dict(version_event,trace=trace),trace,R12)
            swapped=deepcopy(paired)
            swapped['events']['/application/navi/i30usb.dll']['clusters']-=1
            swapped['events']['/application/navi/i30nav.dll']['clusters']+=1
            put(swapped)
            with self.assertRaisesRegex(ValueError,'incomplete'):
                verify_release(path,dict(swapped,trace=trace),trace,R10)
            put(enlarged)
            for rev in (R5,R7,R8,R9,R10,'unknown'):
                with self.assertRaisesRegex(ValueError,'incomplete'):
                    verify_release(path,revised,trace,rev)
            swapped=deepcopy(enlarged)
            swapped['events']['/application/navi/i30usb.dll']['clusters']+=1
            swapped['events']['/application/navi/i30nav.dll']['clusters']-=1
            put(swapped)
            with self.assertRaisesRegex(ValueError,'incomplete'):
                verify_release(path,dict(swapped,trace=trace),trace,R6)
            put(good)
            with self.assertRaisesRegex(ValueError,'trace'):
                verify_release(path,sample,'0'*64)
            for field in ('fat1','fat2','delete','clusters'):
                bad=deepcopy(good)
                bad['events'][first][field]+=1
                put(bad)
                with self.subTest(field=field),self.assertRaisesRegex(ValueError,'disagrees'):
                    verify_release(path,sample,trace)
            for bad in (dict(good,until=good['until']-1),dict(good,events={})):
                put(bad)
                with self.assertRaisesRegex(ValueError,'incomplete'):
                    verify_release(path,dict(bad,trace=trace),trace)
            with self.assertRaises(FileNotFoundError):
                verify_release(path.parent/'missing.json',sample,trace)


if __name__=='__main__':
    unittest.main()
