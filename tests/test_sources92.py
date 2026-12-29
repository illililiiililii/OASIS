from contextlib import contextmanager
from random import Random
from tempfile import TemporaryFile
from unittest import TestCase

from gd13my_camera import CameraIsp
from gd13my_mmio import (EmptyMcSpi, GpTimer, I2cBus, OmapIntc, OmapSdMa, RegisterBank,
                         ReadOnlyHsMmc, SdMaIrq)
from oasis92_sources import packed_sources


@contextmanager
def board():
    with TemporaryFile() as image:
        image.truncate(1024)
        card=ReadOnlyHsMmc(image)
        dma=OmapSdMa(card,None,(None,)*3)
        sources={37:GpTimer(),56:I2cBus({},address_bytes=2,register_bytes=2),57:I2cBus({}),
                 66:EmptyMcSpi(),24:CameraIsp(),65:EmptyMcSpi(),
                 **{12+i:SdMaIrq(dma,i) for i in range(4)},83:card}
        ctrl=OmapIntc(sources)
        for bank in range(3):
            ctrl.write(0x84+bank*32,4,0)
        yield ctrl


def randomize(controller,rand):
    sources=controller.sources
    for line in (56,57):
        bus=sources[line]
        for offset in (4,8):
            RegisterBank.write(bus,offset,2,rand.getrandbits(16))
        bus.remaining=rand.randrange(4)
        bus.transmit, bus.busy=rand.randrange(2),rand.randrange(2)
    for dev,offset,n in ((sources[12].dma,8,8),(sources[24],12,2),
                         (sources[65],24,2),(sources[66],24,2),(sources[83],0x130,3)):
        for i in range(n):
            word=rand.getrandbits(32) if rand.randrange(2) else 1<<rand.randrange(32)
            RegisterBank.write(dev,offset+4*i,4,word)


class Sources(TestCase):
    def test_random_masks_timers_and_resets(self):
        rand=Random(92)
        with board() as original, board() as candidate, packed_sources(candidate) as names:
            self.assertEqual(len(names),10)
            self.assertNotIn('GpTimer',names)
            for ctl in (original,candidate):
                timer=ctl.sources[37]
                timer.write(0x24,4,0x41)
                timer.write(0x1c,4,1)
            for n in range(1024):
                seed=rand.getrandbits(32)
                for ctl in (original,candidate):
                    randomize(ctl,Random(seed))
                    if n%113==0:
                        ctl.write(0x10,4,2)
                    bank=n%3
                    ctl.write(0x84+bank*32,4,seed)
                    timer=ctl.sources[37]
                    timer.write(0x38,4,n+1)
                    RegisterBank.write(timer,0x28,4,n+1)
                    timer.write(0x18,4,1)
                self.assertEqual(original.pending(),candidate.pending())
                self.assertEqual(original.sources[37].data,candidate.sources[37].data)
                self.assertEqual(candidate.sources[37].previous,n+1)
                self.assertEqual(candidate.sources[37].data[0x18]&1,1)
                for irq,dev in original.sources.items():
                    self.assertEqual(dev.irq_pending(),candidate.sources[irq].irq_pending())

    def test_all_i2c_combinations(self):
        with board() as ctrl:
            bus=ctrl.sources[57]
            baseline=bus.irq_pending
            with packed_sources(ctrl):
                for status in range(32):
                    for enable in range(32):
                        for state in range(8):
                            bus.remaining=state&1
                            bus.transmit=bool(state&2)
                            bus.busy=bool(state&4)
                            RegisterBank.write(bus,8,2,status|0xffe0)
                            RegisterBank.write(bus,4,2,enable|0xffe0)
                            self.assertEqual(baseline(),bus.irq_pending())
            self.assertEqual(bus.irq_pending,baseline)

    def test_camera_clear_and_order(self):
        with board() as ctrl:
            cam=ctrl.sources[24]
            card=ctrl.sources[83]
            events=[]
            cam.frame_observer=events.append
            self.assertEqual(ctrl.pending(),[])
            with packed_sources(ctrl):
                for dev,offsets in ((cam,(12,16)),(card,(0x130,0x134,0x138))):
                    for offset in offsets:
                        RegisterBank.write(dev,offset,4,cam.FRAME_IRQ)
                self.assertEqual(ctrl.pending(),[24,83])
                self.assertEqual(ctrl.pending(),[24,83])
                self.assertEqual(events,[])
                cam.write(16,4,cam.FRAME_IRQ)
                self.assertEqual(events,['w1c'])
                self.assertEqual(ctrl.pending(),[83])
                card.write(0x130,4,cam.FRAME_IRQ)
                self.assertEqual(ctrl.pending(),[])
            self.assertIsNone(ctrl._irq_checks)
            self.assertTrue(all('irq_pending' not in vars(dev) for dev in ctrl.sources.values()))

    def test_probe_is_preserved(self):
        with board() as ctrl:
            card=ctrl.sources[83]
            probe=card.read
            card.read=probe
            with self.assertRaises(ValueError),packed_sources(ctrl):
                self.fail()
            self.assertIs(card.read,probe)
            self.assertTrue(all('irq_pending' not in vars(dev) for dev in ctrl.sources.values()))
            del card.read
            with self.assertRaises(RuntimeError),packed_sources(ctrl):
                card.irq_pending=probe
            self.assertIs(card.irq_pending,probe)
            self.assertNotIn('irq_pending',vars(ctrl.sources[24]))

    def test_full_board_usb_dma_is_independent(self):
        from types import SimpleNamespace
        from gd13my_mmio import boot_devices,DebugUart,TouchController
        from oasis92_sources import routed_sources
        with board() as ctl:
            usb=SimpleNamespace(irq_pending=lambda:False,dma_irq_pending=lambda:True)
            board_map=boot_devices(DebugUart(),timer_irq=True,card=ctl.sources[83],musb=usb,
                                   camera=CameraIsp(),touch=TouchController(),dma=ctl.sources[12].dma,
                                   dmb={0x40:object()})
            intc=board_map[0x48200000][1]
            for bank in range(3):
                intc.write(0x84+bank*32,4,0)
            expected=intc.pending()
            self.assertIn(93,expected)
            with packed_sources(intc) as names:
                self.assertEqual(len(names),10)
                self.assertEqual(sorted(routed_sources(intc)),[12,13,14,15,24,56,57,65,66,83])
                self.assertEqual(intc.pending(),expected)
                intc.write(0x8c,4,1<<12)
                self.assertNotIn(12,routed_sources(intc))
                self.assertEqual(intc.pending(),expected)
            self.assertEqual(routed_sources(intc),[])
