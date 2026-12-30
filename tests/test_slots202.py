"""Negative controls for locating a blocked playback slot."""
import unittest
from check202_report import attribute
from check202_slots import markers,ROOT


def sample():
    rows=[]
    tick=0
    for j,n in enumerate([3840,3840,3840,768]*12):
        def attempt(mark,rc):
            rows.extend([(tick,72,0,n),(tick+1,mark,j%4,rc),(tick+2,73,rc,n)])
        if j==4:
            for mark in (202,203,204):
                attempt(mark,33)
                tick+=1000
        attempt(204,0)
        tick+=3
    return rows


class Slots202(unittest.TestCase):
    def test_causal_split(self):
        r=attribute(sample(),4)
        self.assertEqual(r['failures'],dict(before_copy=1,after_copy=1,driver=1))
        self.assertEqual(r['submitted'],48)
        self.assertEqual(r['gaps_over_50ms'][0]['after'],4)

    def test_malformed(self):
        for field,value in [(0,0),(1,205),(2,3),(3,0)]:
            s=sample()
            t=list(s[13])
            t[field]=value
            s[13]=tuple(t)
            with self.assertRaises(AssertionError):attribute(s,4)
        for rows in (sample()[:-1],sample()[3:],sample()[:-3],sample()+sample()):
            with self.assertRaises(AssertionError):attribute(rows,4)

    def test_depth_bounds(self):
        from check203_reserve import change
        src=(ROOT/'src/ce/ce_wave.h').read_text(encoding='utf8')
        for depth in (8,16):
            new=change(src,depth)
            self.assertIn(f'#define I30_PLAYBACK_SLOTS {depth}',new)
            with self.assertRaises(AssertionError):change(new,depth)
        for depth in (4,8.0,15,17,32,None):
            with self.assertRaises(ValueError):change(src,depth)

    def test_source_guard(self):
        src=(ROOT/'src/ce/ce_wave.c').read_text(encoding='utf8')
        out=markers(src)
        self.assertEqual(out.count('waveOutWrite(handle, header, sizeof(*header))'),1)
        for k in (202,203,204):
            self.assertEqual(out.count(f'o50({k},4,index,result);'),1)
        with self.assertRaises(AssertionError):markers(out)
        with self.assertRaises(AssertionError):markers(src+src)
