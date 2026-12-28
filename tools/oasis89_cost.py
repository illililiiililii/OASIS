"""Opt-in host-only observation of nested CE work. No change to clock, IRQ or I/O cadence."""
from contextlib import ExitStack
from functools import wraps
from time import perf_counter_ns


class Cost89:
    def __init__(self, guest, stack: ExitStack):
        self.metrics={}
        self.marks=[]
        self.g=guest
        self.epoch=perf_counter_ns()
        for owner,attr in [
            (guest,'poll_irq'),(guest.irq_controller,'pending'),(guest,'poll_devices'),
            (guest,'publish_frame'),(guest.display,'capture_rgb'),(guest.rear_camera,'service'),
            (guest,'flush_serial')]:
            self._meter(owner,attr,stack)

    def _meter(self,owner,attr,stack):
        old=getattr(owner,attr)
        if attr in vars(owner):
            stack.callback(setattr,owner,attr,old)
        else:
            stack.callback(delattr,owner,attr)
        bucket=self.metrics[attr]=[0,0]

        @wraps(old)
        def watch(*args,**kwargs):
            t=perf_counter_ns()
            try:
                return old(*args,**kwargs)
            finally:
                bucket[1]+=perf_counter_ns()-t
                bucket[0]+=1
        setattr(owner,attr,watch)

    def mark(self,name):
        guest=self.g
        self.marks.append(dict(name=name,wall_ns=perf_counter_ns()-self.epoch,ticks=guest.clock_ticks(),
            wakes=guest.idle_wakes,units=guest.clock_units,irq=dict(guest.irq_counts),
            calls_ns={n:tuple(m) for n,m in self.metrics.items()}))
