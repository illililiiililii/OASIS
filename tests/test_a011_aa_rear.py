"""No phone, vehicle, or boot. Exercise the virtual-only input gates and both camera windows."""
from unittest import TestCase
from unittest.mock import patch
from hashlib import sha256

from check_a011_aa_rear import (TAG,Rear,Controls,main,assess,HOLD_TICKS,
                                STOCK_KEY_PIXELS,STOCK_PRIMARY,R13)
import check_a011_controls as panel


class CameraSession(TestCase):
    def test_exclusive_r13_tag(self):
        args=dict(home=True,renderer=64,route170=True,worker194=True,menu_a011=True,guest=Rear)
        with patch.object(panel,'receipts',side_effect=RuntimeError('receipt only')) as probe:
            with self.assertRaisesRegex(RuntimeError,'receipt only'):
                main(TAG,'retire','stages',**args)
            probe.assert_called_once_with(R13)
            for change in (dict(guest=Controls),dict(home=False),dict(renderer=63),
                           dict(menu_a011=False),dict(worker194=False),dict(route170=False),
                           dict(rotations172=True),dict(copy173=True),dict(art=1)):
                with self.assertRaises(ValueError):main(TAG,'retire','stages',**(args|change))
            for other in (TAG+'1',TAG[:-1]+'4',TAG[:-1]+'5'):
                with self.assertRaises(ValueError):main(other,'retire','stages',**args)
            probe.assert_called_once()

    def test_paint_can_only_observe_a_new_recording(self):
        from check_a011_aa_paint import Paint,TAG as tag,Watch
        from types import SimpleNamespace
        self.assertNotEqual(TAG,tag)
        self.assertIs(Paint.inspect_projection,Rear.inspect_projection)
        for trial,guest in [(tag,Rear),(tag,Controls),(TAG,Paint),(tag+'1',Paint)]:
            with self.assertRaises(ValueError):
                main(trial,'retire','stages',guest=guest,home=True,renderer=64,
                     route170=True,worker194=True,menu_a011=True)
        with patch.object(panel,'receipts',side_effect=RuntimeError('paint receipt')) as probe:
            with self.assertRaisesRegex(RuntimeError,'paint receipt'):
                main(tag,'retire','stages',guest=Paint,home=True,renderer=64,
                     route170=True,worker194=True,menu_a011=True)
            probe.assert_called_once_with(R13)
        watch=Watch.__new__(Watch)
        for phase in ('projected','reverse','released','picture','end'):
            watch.guest=SimpleNamespace(phase=phase)
            self.assertEqual(watch.reverse64,phase=='reverse')

    def trace(self,black):
        pa=0x84177000
        rows=[dict(event='capture74',edge='request',ticks=0,epoch=1,
                   isp=dict(frames=0,rejected=0,irq=0))]
        dark=sha256(bytes(800*480*3)).hexdigest()
        for i in range(64):
            for n,edge in enumerate(('dma','w1c')):
                rows.append(dict(event='camera75',edge=edge,seq=i+1,epoch=1,
                    tick75=i*100+n,expected=i,video_number=i,number=None if i<black else i,
                    rgb=dark if i<black else 'visible',key=0xf818,keys=0 if i<black else STOCK_KEY_PIXELS,
                    primary565=None if i<black else STOCK_PRIMARY,asserted=not n,status=0 if n else 256,
                    dma=dict(address=hex(pa),height=576,pitch=1440,clocks=1440,
                             field_lines=288,field_offset='0x249'),
                    isp=dict(address=pa,pitch=1440,active=True,lock=True,on=True,write=True,
                             clock=True,frames=i+1,rejected=0,irq=i+n),
                    planes=[dict(vid=2,pa=pa,dest=[0,0,800,480],
                                 source=[700,476],stride=1440,span=685400)]))
        return rows+[dict(event='clear',numbers=64-black,ticks=HOLD_TICKS)]

    def test_late_video_cannot_repair_the_first_eight(self):
        for black,ok in ((3,True),(6,True),(7,False),(20,False)):
            result=assess(self.trace(black))
            self.assertIs(result['8']['ok'],ok)
            self.assertTrue(result['64']['ok'])

    def test_rejection_diagnostic_never_relabels_a_good_or_different_capture(self):
        from check_a011_aa_rear_rejection import foreground
        rows=self.trace(0)
        for r in rows[1:-1]:r['key']=0xf818
        with self.assertRaises(ValueError):foreground(rows)
        blank=sha256((0xf818).to_bytes(2,'little')*384000).hexdigest()
        for r in rows[1:3]:
            r.update(keys=384000,primary565=blank)
        result=foreground(rows)
        self.assertFalse(result['windows']['8']['ok'] or result['windows']['64']['ok'])
        self.assertEqual(result['missing_pixels'],23223)
        for index,values in [(1,dict(edge='w1c')),(2,dict(number=1)),(3,dict(keys=384000)),
                             (120,dict(primary565=blank)),(128,dict(expected=0))]:
            with self.subTest(index=index),self.assertRaises(ValueError):
                foreground(rows[:index]+[rows[index]|values]+rows[index+1:])

    def test_no_stale_surface_missing_field_or_early_release(self):
        for field,value in (('primary565','invalid'),('keys',1),('video_number',0),
                            ('asserted',False),('number',12)):
            rows=self.trace(3)
            rows[9][field]=value
            self.assertFalse(any(r['ok'] for r in assess(rows).values()))
        rows=self.trace(3)
        with self.assertRaises(ValueError):assess(rows[:-2]+rows[-1:])
        rows[-1]['ticks']-=1
        with self.assertRaises(ValueError):assess(rows)
