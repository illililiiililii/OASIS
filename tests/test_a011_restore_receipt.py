from unittest import TestCase
from check_a011_restore_receipt import space,END,FLOOR,LIMIT


class Capacity(TestCase):
    def setUp(self):
        self.peak=(LIMIT-2-FLOOR)*512
        self.capacity=(END-2)*512
        self.first=self.peak-512
        self.raw=dict(cluster_bytes=512,data_capacity_bytes=self.capacity,
                      initial_used_bytes=[self.first]*2,peak_used_bytes=[self.first,self.peak],
                      final_used_bytes=[self.first]*2,observed_sector_writes=50)
        self.budget=dict(peak=self.peak,final=self.first,min_free=self.capacity-self.peak,writes=50)

    def test_full_volume_and_guard_floor_are_distinct(self):
        row=space(self.raw,self.budget,self.first)
        self.assertEqual(row['margin_above_floor_at_peak'],0)
        self.assertEqual(row['final_allowance_clusters'],FLOOR+1)
        self.assertGreater(row['final_free'],512*(FLOOR+1))
        more=self.peak+512
        with self.assertRaises(ValueError):
            space(self.raw|dict(peak_used_bytes=[more,self.peak]),
                  self.budget|dict(peak=more,min_free=self.capacity-more),self.first)

    def test_reject_unpaired_or_discontinuous_boundaries(self):
        for delta in (dict(final_used_bytes=[self.peak,self.first]),
                      dict(initial_used_bytes=[self.peak]*2),dict(cluster_bytes=1024),
                      dict(peak_used_bytes=[self.peak-1,self.peak]),dict(observed_sector_writes=51)):
            with self.assertRaises(ValueError):space(self.raw|delta,self.budget,self.first)
