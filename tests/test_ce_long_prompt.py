import unittest
from check150_burst import SIZES,packets
from check150_audit import passed
from check136_profiles import PREFIX,variant


class LongPrompt(unittest.TestCase):
    def test_orderings(self):
        sample=bytes(8)+bytes(range(128))*5
        for seq in (SIZES,SIZES[::-1]):
            out=packets(sample,seq)
            self.assertEqual(len(out),12)
            self.assertEqual([len(b)-8 for b in out],list(seq))
            self.assertEqual(b''.join(b[8:] for b in out),sample[8:]*34)
            self.assertTrue(all(b[:8]==bytes(8) for b in out))
        for bad in (sample[1:],sample+b'xx',b'!'+sample[1:]):
            self.assertRaises(ValueError,packets,bad)
        self.assertRaises(ValueError,packets,sample,(2048,)*12)

    def test_trial_names(self):
        for label,profile in [('Burst','ten143'),('Last','ten143'),('Bound','boundary151'),('Wide','long152'),('Slice','slice154'),('Front','long152'),('Lead','slice154'),('View','slice154')]:
            self.assertEqual(variant(PREFIX+label+'1'),(label,profile))
            for bad in ('','-1','１','1e2'):
                self.assertRaises(ValueError,variant,PREFIX+label+bad)

    def test_aligned_packet_requires_submission(self):
        for seq in (SIZES,SIZES[::-1]):
            guide=[dict(bytes=n,writes=sum(seq[:i+1])//640,remaining_bytes=sum(seq[:i+1])%640)
                   for i,n in enumerate(seq)]
            row=dict(accepted=34,at_stop=34,refused=0,reset_discard=0,pending=0,
                     continuous=True,matched_lcd=30,concurrent=1,guide=guide)
            self.assertTrue(passed(row))
            self.assertFalse(passed(dict(row,variant='View')))
            self.assertFalse(passed(dict(row,matched_lcd=42)))
            self.assertTrue(passed(dict(row,matched_lcd=42,variant='View')))
            for k in ('continuous','accepted','at_stop','matched_lcd','concurrent'):
                self.assertFalse(passed(dict(row,**{k:0})))
            for k in ('refused','reset_discard','pending'):
                self.assertFalse(passed(dict(row,**{k:1})))
            self.assertFalse(passed(dict(row,guide=[])))
            self.assertFalse(passed(dict(row,guide=guide[:-1])))
            self.assertFalse(passed(dict(row,guide=guide[1:]+guide[:1])))
            for packet in guide:
                packet['remaining_bytes']+=640
                self.assertFalse(passed(row))
                packet['writes']-=1
                self.assertFalse(passed(row))
                packet['remaining_bytes']-=640
                self.assertFalse(passed(row))
                packet['writes']+=1
