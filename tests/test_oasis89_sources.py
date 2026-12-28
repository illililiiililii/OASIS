import unittest, random, tempfile
from struct import pack_into
from gd13my_camera import CameraIsp
from gd13my_mmio import I2cBus, GpTimer, ReadOnlyHsMmc, OmapIntc
from oasis89_sources import attach


def fixture(stream,clock):
    return OmapIntc({37:GpTimer(clock),56:I2cBus({}),24:CameraIsp(),83:ReadOnlyHsMmc(stream)})


class Banks(unittest.TestCase):
    def test_latches_order_and_reset(self):
        rand=random.Random(90189)
        t=0
        with tempfile.TemporaryFile() as f:
            f.write(bytes(512))
            f.flush()
            a,b=[fixture(f,lambda:t) for _ in range(2)]
            for ctl in (a,b):
                g=ctl.sources[37]
                g.write(0x24,4,65)
                g.write(0x1c,4,1)
                ctl.pending()
            self.assertEqual(attach(b),[56,24,83])
            with self.assertRaises(ValueError):attach(b)
            for i in range(8192):
                t+=rand.randrange(93)
                seed=[rand.getrandbits(32) for _ in range(12)]
                for ctl in (a,b):
                    cam,mmc,i2c,g=[ctl.sources[n] for n in (24,83,56,37)]
                    if i%61==0:
                        cam.write(4,4,2)
                        mmc.write(0x10,4,2)
                    else:
                        pack_into('<II',cam.data,12,*seed[:2])
                        pack_into('<III',mmc.data,0x130,*seed[2:5])
                        pack_into('<I',i2c.data,4,seed[5])
                        pack_into('<I',i2c.data,8,seed[6])
                    i2c.remaining=i%3
                    i2c.transmit=bool(i%2)
                    i2c.busy=bool(i%7)
                    if i%7==0:
                        g.write(0x18,4,1)
                        g.write(0x38,4,t+5)
                    if i%3==0:
                        for n in range(3):ctl.write(0x84+32*n,4,seed[7+n])
                    if i%5==0:ctl.write(0x100+4*24,4,seed[10])
                self.assertEqual(a.pending(),b.pending())
                for n in (24,37,56,83):
                    x,y=a.sources[n],b.sources[n]
                    self.assertEqual(x.irq_pending(),y.irq_pending())
                    self.assertEqual(x.data,y.data)
                self.assertEqual(a.sources[37].previous,b.sources[37].previous)

    def test_keep_observers(self):
        cam=CameraIsp()
        bus=I2cBus({})
        bus.read=lambda a,b:0
        with self.assertRaises(ValueError):attach(OmapIntc({24:cam,56:bus}))
        self.assertNotIn('irq_pending',vars(cam))
