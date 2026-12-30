"""PC audio path labels use only the existing three-lane samples."""
import unittest
from itertools import product

from oasis92_levels import Recent,hint,quiet_after_ce,route_label,signals


class TestPath(unittest.TestCase):
    def test_change_is_not_simultaneous(self):
        for a,b,word in ((5,6,'BT → CE'),(6,5,'CE → BT')):
            for left in range(2,19):
                self.assertEqual(route_label([a]*left+[b]*(20-left))[0],word)
            self.assertEqual(route_label([a]*2+[0]*16+[b]*2)[0],word)
            self.assertEqual(route_label([a]*2+[4]*16+[b]*2)[0],word)
            self.assertEqual(route_label([a]*19+[b])[0],'복합 신호')
            self.assertEqual(route_label([a]*10+[7]+[b]*9)[0],'복합 신호')
            self.assertEqual(route_label([a]*10+[7]*2+[b]*8)[0],'BT + CE 동시 감지')
            self.assertEqual(route_label([a,b]*10)[0],'BT·CE 교차 감지')
        mix=signals([(1,0,1)]*10+[(0,1,1)]*10)
        self.assertIn('각각',hint(mix))
        self.assertNotIn('동시에',hint(mix))

    def test_isolated_output_and_unknown(self):
        for bit,word in enumerate(('신호 없음','BT 수신 · 출력 미감지','CE 수신 · 출력 미감지',
                                   'BT·CE 수신 · 출력 미감지','기본 출력만 감지',
                                   'BT와 기본 출력','CE와 기본 출력','BT + CE 동시 감지')):
            self.assertEqual(route_label([bit]*20)[0],word)
        self.assertEqual(route_label([5]+[0]*19)[0],'순간 신호')
        for row in ([],[5]*21,[1]*19,[-1]*20,[8]*20,[False]*20,[1.0]*20):
            with self.assertRaises(ValueError):
                route_label(row)

    def test_ordered_quiet_hint_requires_both_lanes_and_a_single_connection(self):
        def history(*bits):
            rows=Recent()
            for i,b in enumerate(bits):
                rows.add(1,i,i+1,(b,)*20 if isinstance(b,int) else b)
            return rows
        empty=signals([(0,0,0)]*20)
        for gap in range(3):
            rows=history(5,*([0]*gap),6,2,6,0,0)
            self.assertTrue(quiet_after_ce(rows.rows))
            self.assertIn('AA에서 재생',hint(empty,rows.rows))
            self.assertNotIn('AA에서 재생',hint(signals([(1,0,1)]*20),rows.rows))
            rows.add(2,10,11,(0,)*20)
            self.assertFalse(quiet_after_ce(rows.rows))
        for tail in range(1,8):
            self.assertFalse(quiet_after_ce(history(5,6,0,0,tail).rows))
        for bits in ((5,0,6,0),(5,0,0,0,6,0,0),(5,7,0,0),(1,6,0,0),(6,5,0,0),
                     (5,2,0,0),(5,4,6,0,0),(5,(6,)+(0,)*19,0,0),((5,)+(0,)*19,6,0,0),
                     (5,6,*([0]*29))):
            self.assertFalse(quiet_after_ce(history(*bits).rows))
        old=history(5,6,0)
        old.add(1,4,5,(0,)*20)
        self.assertFalse(quiet_after_ce(old.rows))

    def test_split_last_bt_interval_before_ce(self):
        def check(first,edge,rest=2):
            past=Recent()
            rows=[first,edge]+[(0,)*20]*rest+[(6,)*20,(0,)*20,(0,)*20]
            for i,row in enumerate(rows):
                past.add('fixed',i,i+1,row)
            return quiet_after_ce(past.rows)
        for edge in ((5,1)+(0,)*18,(1,)+(0,)*19,(5,)+(0,)*19):
            for gap in range(3):
                self.assertTrue(check((5,)*20,edge,gap))
            self.assertFalse(check((5,)*20,edge,3))
            for prior in ((1,)*19+(5,),(5,)*19+(0,),(5,4)+(5,)*18,(5,7)+(5,)*18):
                self.assertFalse(check(prior,edge))
        for edge in ((0,1),(1,1),(5,4),(1,5),(5,2),(0,5),(5,7)):
            self.assertFalse(check((5,)*20,edge+(0,)*18))

    def test_missed_samples_never_masked(self):
        for a,b in product(range(8), repeat=2):
            for n in (1,4,10,19):
                row=[a]*n+[b]*(20-n)
                lost=sum(0<v<4 for v in row)
                if lost:
                    name,color=route_label(row)
                    self.assertEqual(color,'#ffdb96')
                    self.assertIn(f'{lost}회' if any(v&4 for v in row) else '출력 미감지',name)
        self.assertEqual(route_label([1,2]+[7]*18)[0],'BT·CE 수신만 2회')


if __name__=='__main__':
    unittest.main()
