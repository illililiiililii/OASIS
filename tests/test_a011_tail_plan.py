"""No CE or disk modification. Never count a short prefix as completion."""
import unittest
from check_a011_tail_plan import MANAGERS,groups,plan,verify


class TailPlan(unittest.TestCase):
    def test_preceding_layout_controls_both_fat_copies(self):
        for side,head,n,spans in (('install',1509,967,9),('restore',323923,969,9),
                                   ('install',242317,967,8)):
            rows=plan(side,head,1508)
            self.assertEqual(len(rows),3+2*spans)
            self.assertEqual(rows[2]['sector'],334707)
            for copy in (0,1):
                sectors=rows[3+copy::2]
                self.assertEqual([r['copy'] for r in sectors],[copy]*spans)
                self.assertEqual([k for r in sectors for k in range(r['first'],r['last']+1)],
                                 list(range(head,head+n)))
                self.assertTrue(all(r['first']//128==r['last']//128 for r in sectors))
        for head,n in ((0,967),(242317,966),(512000,969)):
            with self.assertRaises(ValueError):list(groups(head,n))

    def test_restore_preparation_is_not_a_product_write(self):
        from check_a011_restore_prepared import app_change
        from struct import pack_into
        for marker in (1509,1510,8192,8319):
            first=3072+marker//128
            keys=(first,first+4608,12288,12288+marker-2)
            before={k:bytes(512) for k in keys}
            after={k:bytearray(512) for k in keys}
            for k in keys[:2]:pack_into('<I',after[k],4*(marker%128),0xfffffff)
            after[keys[2]][224:288]=bytes([1])*64
            after[keys[3]][0]=1
            app_change(before,after,marker)
            for k,off in ((keys[0],4*((marker+1)%128)),(keys[1],4*(marker%128)),
                          (12288,223),(12288,288),(keys[3],0)):
                after[k][off]^=1
                with self.assertRaises(ValueError):app_change(before,after,marker)
                after[k][off]^=1
            with self.assertRaises(ValueError):app_change(before,{**after,120:bytes(512)},marker)
            with self.assertRaises(ValueError):app_change(before,after,marker+1)

    def test_prepared_receipt_is_bound_through_the_restored_cold_boot(self):
        from unittest.mock import patch
        from check_a011_tail_plan import preparation,require_preparation
        self.assertEqual(preparation('install')['expected_writes'],19)
        proof=preparation('restore')
        self.assertEqual(proof['expected_writes'],23)
        self.assertEqual(proof['before_apply']['marker'],proof['marker'])
        prior={'restore-prepared':proof['prepared'],'first_return':{'receipt':proof['prior']}}
        final=dict(prior,**{'restore-applied':{},'restore-cold':{}})
        with patch('check_a011_lineage.read_receipt',return_value=(prior,proof['receipt'])):
            require_preparation(None,prior)
            require_preparation(None,final)
            for key in ('restore-prepared','first_return'):
                with self.assertRaises(ValueError):require_preparation(None,final|{key:{}})
        with patch('check_a011_lineage.read_receipt',return_value=(prior,'0'*64)):
            with self.assertRaises(ValueError):require_preparation(None,final)

    def test_second_restore_does_not_release_intervening_clusters(self):
        rows=plan('restore',167551,1509)
        self.assertEqual(len(rows),23)
        for copy in (0,1):
            blocks=rows[3+copy::2]
            self.assertEqual([r['copy'] for r in blocks],[copy]*10)
            self.assertEqual([r['first']//128 for r in blocks],list(range(1308,1318)))
            self.assertEqual(sum(r['count'] for r in blocks),969)
            self.assertEqual((blocks[1]['first'],blocks[1]['last'],blocks[1]['count']),
                             (167552,167679,60))
        chain=[k for a,b in groups(167551,969) for k in range(a,b+1)]
        self.assertEqual(chain,list(range(167551,167579))+list(range(167647,168588)))

    def test_reordered_or_shortened_trace_is_not_a_new_layout(self):
        for head in (1509,242317):
            rows=[dict(r,cmd=11+i) for i,r in enumerate(plan('install',head,1508))]
            data=dict(marker_cluster=1508,deleted=10,steps=rows,same_chain_as_old_exe=True,
                      backup_sha256=MANAGERS['install'][1],manager_sha256=MANAGERS['restore'][1],
                      backup_clusters=967)
            self.assertEqual(verify('install',head,1508,data),len(rows))
            for wrong in (rows[:-2],rows[:-1],rows+[rows[-1]],rows[:3]+rows[4:]+rows[3:4],
                          rows[:-1]+[dict(rows[-1],sector=99)]):
                with self.assertRaises(ValueError):verify('install',head,1508,dict(data,steps=wrong))
            with self.assertRaises(ValueError):verify('install',head+1,1508,data)
            with self.assertRaises(ValueError):verify('install',head,1509,data)
            with self.assertRaises(ValueError):verify('install',head,1508,dict(data,backup_sha256='0'*64))
