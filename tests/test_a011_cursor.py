"""Synthetic cluster intervals and real pinned R13 observations, no CE."""
from unittest import TestCase
import json
from pathlib import Path

from check_a011_cursor import join,trial,exposure,END,MANAGER


class Cursor(TestCase):
    def test_no_crossing_prior_manager_or_reusing_later_release(self):
        old={'later':[(2,10)]}
        free=[(20,24)]
        size={MANAGER:5,'later':1}
        self.assertIsNone(trial(free,20,old,size,[MANAGER,'later']))
        self.assertEqual(trial(free,20,old,size,['later',MANAGER]),
                         {'later':[(20,1)],MANAGER:[(21,3),(2,2)]})
        self.assertEqual(free,[(20,24)])

    def test_pool_must_join_adjacent_ranges_but_never_intersections(self):
        self.assertEqual(join([(10,12),(4,8),(8,10)]),[(4,12)])
        for bad in ([(1,9)],[(5,6),(5,8)],[(4,8),(8,END+1)],[(4,8),(8,8)]):
            with self.assertRaises(ValueError):join(bad)

    def test_subtraction_and_release_cannot_fill_a_protected_gap(self):
        from check_a011_cursor_order import gaps,return_inputs
        for pool in ([(2,14)],[(2,6),(8,13)],[(4,5),(10,11)]):
            for a in range(2,16):
                for b in range(a+1,17):
                    result=gaps(pool,[(a,b)])
                    allowed={k for x,y in pool for k in range(x,y)}-set(range(a,b))
                    self.assertEqual([k for x,y in result for k in range(x,y)],sorted(allowed))
        source={MANAGER:[(2,3)],'late':[(5,8)]}
        free,_,returned=return_inputs([(2,9),(10,14)],source,list(source))
        self.assertEqual(free,[(13,14)])
        self.assertEqual(returned,{'late':[(5,9),(10,13)]})

    def test_prediction_is_not_an_assumption_about_actual_return(self):
        from check_a011_cursor import compare
        from check_a011_cursor_order import acceptable,span
        doc=Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis91'
        forecast=json.loads((doc/'a011-r13-cycle2-cursor.json').read_bytes())['predictions'][0]
        runs=forecast['media']['runs']
        report=compare(1509,[(91631,967)],runs)
        self.assertTrue(report['marker_match'] and report['manager_match'] and report['media_match'])
        self.assertTrue(acceptable(runs))
        first=json.loads((doc/'a011-r13-restore.json').read_bytes())['history']['restore-applied']
        previous=first['media_runs']
        other=compare(1510,[(242317,967)],previous)
        self.assertFalse(other['marker_match'] or other['manager_match'] or other['media_match'])
        self.assertFalse(acceptable(previous))
        self.assertTrue(other['observed']['backwards'])
        for name,interval in [('camera',(184,1684)),('undo-camera',(151266,152766))]:
            row=json.loads((doc/('a011-r13-'+name+'.json')).read_bytes())
            record=row.get('observation',row)['record674']
            self.assertEqual((record['first'],record['last']),interval)
        self.assertEqual(len(span([(2,184),(300,1501)],184,1684)),1)
        self.assertEqual(len(span([(2,185),(300,1500)],184,1684)),2)

    def test_sensitivity_does_not_predict_a_camera_verdict(self):
        doc=Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis91'
        first=json.loads((doc/'a011-r13-restore.json').read_bytes())
        old=exposure(first['history']['restore-applied']['media_runs'])
        install=exposure(json.loads((doc/'a011-r13-cycle2-install-apply.json').read_bytes())['media']['runs'])
        self.assertTrue(old['backwards'] and old['overlap_3083_3091'])
        self.assertFalse(install['backwards'] or install['overlap_3083_3091'])
        for bad in ([(2,152766)],[(2,152766),(2,1)],[(2,152767),(3,0)],[(2,152766),(END,1)]):
            with self.assertRaises(ValueError):exposure(bad)
