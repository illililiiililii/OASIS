import unittest

from oasis63_cadence import partition


class Cadence(unittest.TestCase):
    def sample(self):
        return [[t,t*32,k,ch,op,n,10,idx+4,8,idx] for t,k,ch,op,n,idx in (
            (2,1,4,0,1382,32),(8,11,4,4096,6,32),(8,8,0,1,1372,32),
            (19,2,4,32772,0,32),(39,1,4,0,1383,33))]

    def test_one_complete_pair(self):
        summary=partition(self.sample())
        self.assertEqual(summary['pairs'],1)
        self.assertEqual(summary['host_ms']['ack_to_data'],20)
        self.assertEqual(summary['guest_ms']['data_to_data'],36.133)

    def test_reject_cross_session_and_sparse_samples(self):
        for index,column,value in ((4,9,64),(4,7,60),(4,8,9),(3,2,3),(3,1,0),(2,5,20),(1,4,0)):
            rows=self.sample()
            rows[index][column]=value
            with self.assertRaises(ValueError):
                partition(rows)
