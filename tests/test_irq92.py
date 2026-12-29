"""Check the observer against the unmodified deadline and interrupt path."""
from types import SimpleNamespace
import unittest

from unicorn.arm_const import UC_ARM_REG_CPSR

from check92_irq import observe
from test_dispatch91 import Sample


class Measuring(unittest.TestCase):
    def test_comparison(self):
        a,b=Sample(False),Sample(False)
        b.phone_port=SimpleNamespace(video_started=False)
        with observe(b) as stages:
            with self.assertRaises(ValueError),observe(b):
                pass
            for n in range(2000):
                if n==1000:
                    b.phone_port.video_started=True
                for r in (a,b):
                    controller=r.irq_controller
                    if n%13==1:
                        controller.write(0x48,4,1)
                        r.cpu.reg_write(UC_ARM_REG_CPSR,0x13)
                        r.timer.write(0x18,4,1)
                        r.timer.write(0x38,4,(r.timer.counter()+4)&0xffffffff)
                    if n%31==3:
                        r.cpu.reg_write(UC_ARM_REG_CPSR,0x93)
                    controller.sources[0].data[4]=controller.sources[0].data[8]=2 if n%17<6 else 0
                    if n%29==4:
                        controller.write(0x8c,4,1)
                    if n%29==8:
                        controller.write(0x88,4,1)
                    r.step(n*729)
                self.assertEqual(a.state(),b.state())
                self.assertEqual(a.irq_controller.pending(),b.irq_controller.pending())
        self.assertEqual(set(stages),{'setup','video'})
        for stage in stages.values():
            self.assertEqual(stage['irq_calls'],1000)
            self.assertLess(stage['source_calls'],1000)
            self.assertGreater(stage['source_calls'],stage['empty'])
            self.assertGreater(stage['empty'],0)
            self.assertLess(stage['source_ns'],stage['irq_wall_ns'])
            self.assertLess(stage['irq_wall_ns'],stage['wall_ns'])
            self.assertTrue(stage['delivered'][37] and stage['delivered'][0])
        self.assertNotIn('poll_irq',vars(b))
        self.assertNotIn('pending',vars(b.irq_controller))

    def test_restore_on_exception(self):
        r=Sample(False)
        r.phone_port=SimpleNamespace(video_started=False)
        with self.assertRaises(ZeroDivisionError),observe(r):
            raise ZeroDivisionError
        self.assertNotIn('poll_irq',vars(r))
        self.assertNotIn('pending',vars(r.irq_controller))
