"""Count IRQ decision work in one synthetic CE guest. Never attach to a user process."""
from collections import Counter
from contextlib import contextmanager
import json
from time import perf_counter_ns,thread_time_ns

from gd13my_mmio import OmapIntc


class Period:
    def __init__(self,guest):
        self.start=perf_counter_ns()
        self.cpu=thread_time_ns()
        self.initial_units=guest.clock_units
        self.ticks=guest.clock_ticks()
        self.irqs0=guest.irq_counts.copy()
        self.calls=self.wait=self.pending=self.pin_ns=self.empty=self.max_ns=0
        self.active=0
        self.routes=Counter()
        self.sampled=0

    def finish(self,guest):
        span=perf_counter_ns()-self.start
        cpu=thread_time_ns()-self.cpu
        irq=guest.irq_counts-self.irqs0
        return dict(wall_ns=span,thread_ns=cpu,ticks=guest.clock_ticks()-self.ticks,
                    units=guest.clock_units-self.initial_units,irq_calls=self.calls,active=self.active,
                    irq_wall_ns=self.wait,source_calls=self.pending,source_ns=self.pin_ns,
                    empty=self.empty,peak_irq_ns=self.max_ns,delivered=dict(irq),
                    routed_sample_count=self.sampled,routed_counts=dict(self.routes))


@contextmanager
def observe(guest, *, installed=None):
    peer=guest.phone_port
    ctl=guest.irq_controller
    if (not __debug__ or type(ctl) is not OmapIntc or vars(ctl).get('pending') is not installed
            or 'poll_irq' in vars(guest) or guest._native_clock is None):
        raise ValueError('one fresh native CE required')
    poll=guest.poll_irq
    pins=ctl.pending
    results={}
    setup=period=Period(guest)
    measured=False

    def pending():
        if not measured:
            return pins()
        before=perf_counter_ns()
        value=pins()
        elapsed=perf_counter_ns()-before
        period.pending+=1
        period.pin_ns+=elapsed
        if not value:
            period.empty+=1
        if period.pending%251==1:
            period.sampled+=1
            period.routes.update(irq for irq,fn,routed in ctl._irq_checks if routed)
        return value

    def check(cpu,addr):
        nonlocal period,measured
        if period is setup and peer.video_started:
            results['setup']=period.finish(guest)
            period=Period(guest)
        period.calls+=1
        if ctl.active is not None:
            period.active+=1
        measured=True
        try:
            begin=perf_counter_ns()
            result=poll(cpu,addr)
            elapsed=perf_counter_ns()-begin
            period.wait+=elapsed
            if elapsed>period.max_ns:
                period.max_ns=elapsed
            return result
        finally:
            measured=False

    guest.poll_irq=check
    ctl.pending=pending
    try:
        yield results
    finally:
        if guest.poll_irq is not check or ctl.pending is not pending:
            raise RuntimeError('overlapping IRQ trial')
        del guest.poll_irq
        if installed is None:
            del ctl.pending
        else:
            ctl.pending=installed
        results['setup' if period is setup else 'video']=period.finish(guest)


def measure(guest,run,seconds,*,pins=False):
    from check89_guest import Pending89
    if type(guest.phone_port) is not Pending89 or not guest.phone_port.paired92:
        raise ValueError('synthetic paired pilot required')
    file=guest.output.parent/'irq92.json'
    group='mtls89p92videoPendingDrainPairRows'+('Pins' if pins else 'Irq')
    if (file.resolve()!=file or file.exists() or not file.parent.name.startswith(group)):
        raise ValueError('fresh comparison directory required')
    if pins:
        from check92_pins import native,EXT
        with native(guest.irq_controller) as installed, observe(guest,installed=installed) as results:
            out=run(seconds)
        with (file.parent/'pin92.json').open('x') as info:
            json.dump(dict(extension=EXT),info)
    else:
        with observe(guest) as results:
            out=run(seconds)
    with file.open('x') as stream:
        json.dump(results,stream,indent=2,allow_nan=False)
    return out
