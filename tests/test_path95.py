"""PC audio path labels use only the existing three-lane samples."""
import unittest
from itertools import product

from oasis92_levels import hint,route_label,signals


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
