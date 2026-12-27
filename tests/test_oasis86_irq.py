import unittest
from gd13my_camera import CameraIsp
from gd13my_countdown import FPS
from oasis76_lifetime import Capture, BASE, CAM, SIZE


class Tail(unittest.TestCase):
    def sample(self, clear_first, clear_last):
        now=[0.0]
        c=CameraIsp(now=lambda:now[0])
        addr=BASE+3200*480
        data=[]
        def trace(op):
            data.append(dict(op=op,pa=c.read(c.ADDRESS,4),frames=c.frames,irq=c.completed_irqs,
                          on=bool(c.read(c.PCR,4)&1),enable=c.read(c.IRQ_ENABLE,4),
                          status=c.read(c.IRQ_STATUS,4),dma=c.last_dma))
        c.bus_observer=trace
        for k,v in ((c.CTRL,c.CCDC_CLOCK),(c.SYN_MODE,c.CAPTURE_WRITE),(c.STRIDE,1440),
                    (c.HORZ_INFO,1439),(c.VERT_LINES,287),(c.FIELD_OFFSET,0x249),
                    (c.IRQ_ENABLE,c.FRAME_IRQ),(c.ADDRESS,addr),(c.PCR,1)):
            c.write(k,4,v)
        stores=[]
        for clear in (clear_first,clear_last):
            c.service(lambda a,n:(a,n)==(addr,SIZE),lambda a,b:stores.append((a,len(b))))
            if clear:
                c.write(c.IRQ_STATUS,4,c.FRAME_IRQ)
            now[0]+=1.5/FPS
        c.write(c.PCR,4,0)
        self.assertEqual(stores,[(addr,SIZE)]*2)
        return data

    def audit(self,rows):
        addr=BASE+3200*480
        cap=Capture()
        for row in rows:
            cap.bus(row,{1:(addr,addr+SIZE,CAM)})
        cap.release(addr)

    def test_last_pending_and_coalesced_have_same_count(self):
        lost=self.sample(False,True)
        pending=self.sample(True,False)
        for r,flag in ((lost,0),(pending,256)):
            end=r[-1]
            self.assertEqual((end['frames'],end['irq'],end['status']),(2,1,flag))
            with self.assertRaises(ValueError):
                self.audit(r)
        self.audit(self.sample(True,True))

    def test_reject_counter_only_or_masked_instrumented_capture(self):
        rows=self.sample(True,True)
        for i,k,v in ((2,'enable',0),(2,'status',0),(3,'status',256),(-1,'status',2048)):
            copy=rows.copy()
            copy[i]=dict(rows[i],**{k:v})
            with self.assertRaises(ValueError):
                self.audit(copy)
        del rows[1]['enable']
        with self.assertRaises(ValueError):
            self.audit(rows)
