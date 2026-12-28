import unittest
from check89_pilot import marker,clips,pin
from importlib.util import find_spec
HAS_NUMPY=find_spec('numpy') is not None
if HAS_NUMPY:
    from check89_match import templates,reference,match,difference,stats,np


class Pilot(unittest.TestCase):
    def test_boundaries(self):
        img=bytearray(b'P6\n800 480\n255\n'+bytes([255,0,0])*384000)
        for y in range(16,48):
            i=15+y*2400+11*3
            img[i:i+192]=bytes([255,179,180])*64
        self.assertTrue(marker(img,11)['ok'])
        self.assertFalse(marker(img,22)['ok'])
        self.assertFalse(marker(img[1:],11)['ok'])
        img[15+44*2400+11*3+1]=0
        self.assertFalse(marker(img,11)['ok'])
        if HAS_NUMPY:
            with self.assertRaises(ValueError):difference(bytes(7))

    @unittest.skipUnless(HAS_NUMPY,'NumPy required for the correlation probe')
    def test_gaps_and_replays(self):
        self.assertNotEqual(pin(clips(36)),pin(clips(37)))
        a,b=reference(36),reference(37)
        pilot=templates(48000)
        full=stats(match(np.r_[a,b],pilot,48000),48000)
        self.assertEqual(full['landmarks'],[128,128])
        self.assertFalse(full['multiple'] or full['order_conflicts'] or full['spacing_anomalies'])
        # Remove one complete 1024-sample source, duplicate and reorder blocks.
        p=np.r_[a[:1024],a[2048:],a[:1024],b[1024:2048],b[:1024],b[2048:]]
        bad=stats(match(p,pilot,48000),48000)
        self.assertEqual(bad['missing'],[4,5,6,7])
        self.assertEqual([x[0] for x in bad['multiple']],[0,1,2,3])
        self.assertIn(132,bad['order_conflicts'])
        unmarked=np.sin(np.arange(48000)*np.pi*2*441/48000)
        self.assertFalse(any(x[0] is not None for x in match(unmarked,pilot[:20],48000)))

    @unittest.skipUnless(HAS_NUMPY,'NumPy required for the correlation probe')
    def test_downsampled_and_gated(self):
        a,b=reference(36),reference(37)
        x=np.r_[a,b]
        y=np.interp(np.arange(0,len(x),160/147),np.arange(len(x)),x)
        test=stats(match(y,templates(44100),44100),44100)
        self.assertEqual(test['landmarks'],[128,128])
        self.assertFalse(test['multiple'] or test['order_conflicts'] or test['spacing_anomalies'])
