"""Run the local Win64 comparison only when explicitly requested."""
from concurrent.futures import ThreadPoolExecutor
from random import Random
from types import SimpleNamespace
import unittest

from check92_pins import load,native,source
from gd13my_mmio import OmapGpio,OmapUart,RegisterBank
from gd13my_musb import HostMusb
from test_sources92 import board,randomize


def wire(ctl):
    musb=HostMusb(None)
    musb.packed_irq89=True
    ctl.sources.update({72:OmapUart(),29:OmapGpio(1<<28),32:OmapGpio(0x8000000f),92:musb,
                        93:SimpleNamespace(irq_pending=musb.dma_irq_pending)})
    ctl._irq_checks=None


def fill(ctl,seed):
    rng=Random(seed)
    randomize(ctl,rng)
    dev=ctl.sources
    uart=dev[72]
    uart.input.clear()
    uart.tx_empty=bool(rng.getrandbits(1))
    uart.data[4]=rng.getrandbits(8)
    if rng.getrandbits(1):
        uart.input.append(8)
    dev[92].data[2:12]=rng.randbytes(10)
    dev[92].data[512]=rng.getrandbits(1)
    dev[29].inputs=rng.getrandbits(32)
    dev[29].data[0x1c:0x20]=(1<<28).to_bytes(4,'little')
    dev[29].data[0x40:0x48]=rng.randbytes(8)
    pins=dev[32]
    pins.inputs=rng.getrandbits(32)
    pins.data[0x18:0x20]=rng.randbytes(8)
    pins.data[0x40:0x48]=rng.randbytes(8)
    if seed&1:
        pins.data[0x18:0x1c]=bytes(4)
    timer=dev[37]
    timer.write(0x24,4,65)
    timer.write(0x1c,4,1)
    timer.write(0x38,4,seed+1)
    RegisterBank.write(timer,0x28,4,seed+1)
    timer.write(0x18,4,1)


class Pins(unittest.TestCase):
    def test_full_board_and_timer_side_effects(self):
        rng=Random(92)
        with board() as a, board() as b:
            for ctl in a,b:
                wire(ctl)
            with native(b):
                self.assertEqual({source(d.irq_pending)[0] for d in b.sources.values()},set(range(13)))
                for i in range(2048):
                    mask=rng.getrandbits(32) if i%5 else 0
                    for ctl in a,b:
                        if i%137==0:
                            ctl.write(16,4,2)
                        if i%17==0:
                            ctl.write(0x84+32*((i//17)%3),4,mask)
                        if i%89==0:
                            ctl.write(0x100+4*72,4,1 if i%2 else 0)
                        fill(ctl,i)
                    self.assertEqual(a.pending(),b.pending())
                    self.assertEqual(a.sources[37].previous,b.sources[37].previous)
                    self.assertEqual(a.sources[37].data,b.sources[37].data)
                    self.assertEqual(a.sources[72].input,b.sources[72].input)
                    self.assertEqual(a.sources[92].data,b.sources[92].data)
                    for bank in range(3):
                        reg=0x98+32*bank
                        self.assertEqual(a.read(reg,4),b.read(reg,4))
            self.assertNotIn('pending',vars(b))

    def test_i2c_busy_and_fifos(self):
        scan=load()
        with board() as ctl:
            dev=ctl.sources[56]
            plan=((56,True,*source(dev.irq_pending)),)
            for i in range(8192):
                dev.remaining=i&1
                dev.busy=bool(i&2)
                dev.transmit=bool(i&4)
                dev.data[8]=(i>>3)&31
                dev.data[4]=(i>>8)&31
                self.assertEqual(scan(plan),[56] if dev.irq_pending() else [])

    def test_order_and_instrumentation(self):
        log=[]
        with board() as ctl:
            wire(ctl)
            first=ctl.sources[72]
            first.interrupt_id=lambda:log.append(72) or 4
            self.assertEqual(source(first.irq_pending)[0],0)
            ctl.sources[56].irq_pending=lambda:log.append(56) or True
            ctl.sources[93].irq_pending=lambda:log.append(93) or True
            with native(ctl):
                old=ctl.pending
                for _ in range(4):
                    self.assertEqual(ctl.pending(),[56,72,93])
                with ThreadPoolExecutor(1) as pool:
                    self.assertRaises(RuntimeError,pool.submit(old).result)
                self.assertEqual(log,[56,72,93]*4)
                ctl.sources[93].irq_pending=lambda:1/0
                ctl._irq_checks=None
                self.assertRaises(ZeroDivisionError,ctl.pending)
                self.assertRaises(ZeroDivisionError,ctl.pending)
            self.assertRaises(RuntimeError,old)

    def test_measurement_preserves_order(self):
        from check92_irq import observe
        from test_dispatch91 import Sample,UC_ARM_REG_CPSR
        a,b=Sample(False),Sample(False)
        for guest in a,b:
            guest.phone_port=SimpleNamespace(video_started=False)
        ctl=b.irq_controller
        with native(ctl) as installed:
            with observe(b,installed=installed) as phases:
                for n in range(1200):
                    if n==600:
                        b.phone_port.video_started=True
                    for guest in a,b:
                        if n%5==2:
                            guest.irq_controller.write(0x48,4,1)
                            guest.cpu.reg_write(UC_ARM_REG_CPSR,0x13)
                        guest.irq_controller.sources[72].data[4]=2 if n%13==4 else 0
                        guest.step(1077*n)
                    self.assertEqual(a.state(),b.state())
            self.assertIs(ctl.pending,installed)
            self.assertEqual(phases['video']['irq_calls'],600)
        self.assertNotIn('pending',vars(ctl))

    def test_bad_input(self):
        scan=load()
        for seq in ([],((),),((0,1,1,0),),((1,True,99,OmapUart()),),
                    ((1,True,3,SimpleNamespace(data=bytearray(200))),)):
            with self.assertRaises((TypeError,ValueError)):
                scan(seq)


if __name__=='__main__':
    unittest.main()
