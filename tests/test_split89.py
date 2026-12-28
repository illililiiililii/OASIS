import unittest
from check89_split import classify, CHECKS


class Split(unittest.TestCase):
    def test_scope(self):
        self.assertEqual(len(CHECKS),len(set(CHECKS.values())))
        self.assertTrue(all(0x78b4<=k<=0x7d78 and not k%4 for k in CHECKS))

    def test_offset(self):
        for x,y,name in [(0,0,'lcd'),(800,0,'sibling'),(800,-1,'other_y'),
                         (799,0,'other_x'),(801,0,'other_x'),(-800,0,'other_x')]:
            self.assertEqual(classify('offset',{2:y,3:x}.get),name)

    def test_discrete_results_only(self):
        for raw,correct in [(62,'parked'),(63,'handled'),(0,'refusal'),(1,'other')]:
            self.assertEqual(classify('reply',{0:raw}.get),correct)
        for raw,correct in [(12,'map'),(24,'menu'),(0,'other')]:
            self.assertEqual(classify('shot',{0:raw}.get),correct)
        for key in set(CHECKS.values())-{'offset','reply','shot'}:
            self.assertEqual(classify(key,None),'reached')
