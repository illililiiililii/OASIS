"""No guest boot. Validate closed-observer constraints and short memory reads."""
import unittest
from unittest.mock import Mock

from check_a011_wave_boundary import Boundary,chunks,verify
from check_a011_pair import folder,R12,PREFIX,read,app_files
from check_a011_readback import record
import pefile


class WaveBoundary(unittest.TestCase):
    def test_deployment_image_excluded(self):
        args=record('enhanced',R12)
        pair=read(folder('enhanced',R12)/'USB/GD13MY',tuple(args['archive']))
        raw,=[v for k,v in app_files(*pair) if k.casefold()==PREFIX+'i30usb.dll']
        with pefile.PE(data=raw) as pe:
            with self.assertRaisesRegex(ValueError,'isolated R12'):verify(pe)

    def test_music_trial_rejects_deployment(self):
        from oasis50_audio import AudioMonitor
        args=record('enhanced',R12)
        pair=read(folder('enhanced',R12)/'USB/GD13MY',tuple(args['archive']))
        raw,=[v for k,v in app_files(*pair) if k.casefold()==PREFIX+'i30usb.dll']
        with self.assertRaisesRegex(ValueError,'unexpected drained trial'):
            AudioMonitor(raw,drained_trial=True)
        with pefile.PE(data=raw) as pe:
            with self.assertRaisesRegex(ValueError,'unexpected drained trial'):
                verify(pe,drained=True)

    def test_observer_requires_exact_waveout_import(self):
        from check_a011_wave_boundary import CALL,STUB,SITE,verified_call
        from types import SimpleNamespace
        from struct import pack_into
        image=bytearray(CALL+12)
        image[CALL-8:CALL+12]=SITE
        image[STUB:STUB+12]=bytes.fromhex('04c09fe500c09ce51cff2fe1')
        pack_into('<I',image,STUB+12,0x4000)
        imp=SimpleNamespace(ordinal=387,address=0x4000)
        module=SimpleNamespace(dll=b'COREDLL.dll',imports=[imp])
        pe=SimpleNamespace(DIRECTORY_ENTRY_IMPORT=[module])
        self.assertEqual(verified_call(pe,image,CALL),(CALL,SITE))
        for field in ('ordinal','address'):
            setattr(imp,field,getattr(imp,field)+1)
            with self.assertRaises(ValueError):verified_call(pe,image,CALL)
            setattr(imp,field,getattr(imp,field)-1)
        for pos in (STUB,STUB+12,CALL,CALL+3):
            image[pos]^=1
            with self.assertRaises(ValueError):verified_call(pe,image,CALL)
            image[pos]^=1

    def test_crossing_a_page_never_reads_its_neighbor_as_contiguous(self):
        def read(addr,size):
            self.assertEqual(addr//1024,(addr+size-1)//1024)
            return bytes([addr//1024])*size
        data=b''.join(chunks(read,4094,3840))
        self.assertEqual(data,bytes([3])*2+bytes([4])*1024+bytes([5])*1024+
                         bytes([6])*1024+bytes([7])*766)

    def test_invalid_buffer_never_issues_reads(self):
        read=Mock()
        for start,size in ((-1,8),(0,8),(4096,0),(1,3841),(0xfffffff9,8)):
            with self.assertRaises(ValueError):list(chunks(read,start,size))
        read.assert_not_called()

    def test_short_page_is_not_silent_pcm(self):
        for result in (None,b'',bytes(23)):
            with self.assertRaises(ValueError):list(chunks(lambda *args:result,1024,24))

    def test_first_accepted_packet_is_checked_in_order(self):
        from check_a011_restart_receipt import around_restart
        music=[(n*10,0,0) for n in range(9)]
        def check(rows):
            return around_restart(rows,music,100,'expected')
        row=dict(begin=137,end=142,frames=960,result=0,nonzero=True,sha256='expected')
        rejected=dict(row,begin=131,end=133,result=33)
        valid=check([rejected,row])
        self.assertEqual((valid['waveout_begin'],valid['waveout_end'],valid['refusals']),(37,42,1))
        with self.assertRaises(ValueError):check([rejected])
        with self.assertRaises(ValueError):check([row,rejected])
        with self.assertRaises(ValueError):check([dict(row,end=135)])
        for changed in (dict(nonzero=False),dict(sha256='different'),dict(frames=480)):
            with self.assertRaises(AssertionError):check([dict(row,**changed)])
        with self.assertRaises(AssertionError):check([dict(row,begin=128)])

    def test_mix_intervals_are_whole_and_submission_specific(self):
        from check_a011_wave_boundary import mix_intervals
        writes=[dict(begin=20,end=21,result=0,frames=960),dict(begin=30,end=32,result=33,frames=960)]
        def check(indices,loops):
            return mix_intervals(dict(full_mix_indices=indices,full_mix_intervals=loops,wave_submissions=writes))
        self.assertEqual(check([],[]),[])
        self.assertEqual(check([0,1],[[1,20],[21,27]]),[[1,20],[21,27]])
        for bad in ([0,0],[1,0],[0,2],[-1,1],[0,True],[1]):
            with self.assertRaises(ValueError):check(bad,[[1,20],[21,27]])
        for bad in ([19,24],[25,24],[22,31],[23.0,24]):
            with self.assertRaises(ValueError):check([1],[bad])
        writes[1]['frames']=480
        with self.assertRaises(ValueError):check([1],[[22,24]])

    def test_incomplete_observations(self):
        for bound,rows,pending in ((False,[{}],None),(True,[],None),(True,[{}],{})):
            trace=Boundary.__new__(Boundary)
            trace.bound,trace.rows,trace.pending=bound,rows,pending
            with self.assertRaises(ValueError):trace.finish()
