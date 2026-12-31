from unittest import TestCase
from check_a011_restore_receipt import space,END,FLOOR,LIMIT


class MenuOrder(TestCase):
    def test_require_one_complete_response_at_the_requested_level(self):
        from check_a011_restore_menu import sequence
        prefix=b'CMAP::SendGetVolume()\n'*2+b'CMAP::SendSetVolume() SEND - DeviceID:0xD0, FnCode:0xC1 (Vol=9)\n'
        receipt=b'ImmediateMsgProc devID (0xd0) FCode 0xd1, lpData[0] 0x9\n'
        done=b'OnMsgReproc devID 0xd0, protocol->bFuncCode 0xd1\n'
        menu=b'CShotMngr::CreateShot(24)\n'
        self.assertEqual(sequence(prefix+menu+receipt+done),['set','menu','received','processed'])
        self.assertEqual(sequence(prefix+receipt+done+menu),['set','received','processed','menu'])
        for part in (b'',receipt*2,receipt.replace(b'0x9',b'0x8')):
            with self.assertRaises(ValueError):sequence(prefix+part+done+menu)


class CompletionMatch(TestCase):
    def test_bind_the_menu_to_the_volume_and_final_fat_cut(self):
        from check_a011_restore_receipt import tie_completion
        raw=dict(members=119,volume_sha256='vol')
        final=dict(tail_closed=True,outstanding=[0,0],fats_equal=True,backup_present=False)
        proof=dict(cycle=2,physical=False,virtual_completion=True,physical_power_cut_verified=False,
                   cold_receipt='abc',side='restore',members=119,volume='vol',
                   observations=[dict(tail_closed=False),final])
        def apply(row):tie_completion(row,'restore-cold','abc',raw)
        apply(proof)
        for key,value in [('cold_receipt','old'),('side','install'),('members',125),
                          ('volume','other'),('physical',True),('cycle',1),('observations',[]),
                          ('observations',[final,final]),('observations',[dict(final,outstanding=[1,0])]),
                          ('observations',[dict(final,backup_present=True)])]:
            with self.assertRaises(ValueError):apply(proof|{key:value})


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
