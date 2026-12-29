"""IRQ source change tracking experiment. One unclaimed virtual CE process only."""
from contextlib import contextmanager,ExitStack
from functools import wraps
import json
import sys
from unittest.mock import patch

from emulate_gd13my import KernelRun
from view_gd13my import WindowedRun
from gd13my_mmio import GpTimer,OmapIntc
from check92_current import ROOT,run
from check92_panel_report import audit
from check92_thunk_report import panels


class EmptyLines:
    """Only a *negative* result is reusable between two synchronous board events."""
    def __init__(self,ctl,shadow):
        if not __debug__ or type(ctl) is not OmapIntc or 'pending' in vars(ctl):
            raise ValueError('unmodified .061 board required')
        self.ctl=ctl
        self.base=ctl.pending
        self.timer=ctl.sources[37]
        if type(self.timer) is not GpTimer or sum(isinstance(x,GpTimer) for x in ctl.sources.values())!=1:
            raise ValueError('one clocked source required')
        self.shadow=shadow
        self.calls=self.hits=self.changed=self.timer_hits=self.inside=0
        self.empty=None

    def pending(self):
        route=self.ctl._irq_checks
        self.calls+=1
        if self.inside:
            self.empty=None
            return self.base()
        if route is not None and route is self.empty:
            # Keep the timer at every original observation including masked
            # matches, wrap and W1C. Other devices are synchronous producers.
            self.hits+=1
            if self.shadow:
                actual=self.base()
                if actual not in ([],[37]):
                    self.changed+=1
                    raise AssertionError(('line changed without owner notification',actual))
                active=bool(self.timer.data[0x18]&self.timer.data[0x1c]&1)
                if actual!=([37] if active and route[0][2] else []):
                    raise AssertionError('timer mismatch')
                if actual:
                    self.timer_hits+=1
                return actual
            if self.timer.irq_pending() and route[0][2]:
                self.timer_hits+=1
                return [37]
            return []
        self.empty=None
        actual=self.base()
        if not actual:
            plan=self.ctl._irq_checks
            if not plan or plan[0][0]!=37 or plan[0][1]!=self.timer.irq_pending:
                raise AssertionError('unexpected interrupt order')
            self.empty=plan
        return actual

    def report(self):
        return dict(shadow=self.shadow,checks=self.calls,clean=self.hits,timer_hits=self.timer_hits,
                    unannounced_changes=self.changed)


@contextmanager
def trial(shadow):
    owner=None
    reports=[]
    def wrap(fn):
        @wraps(fn)
        def event(board,*args):
            if owner is None:
                return fn(board,*args)
            owner.empty=None
            owner.inside+=1
            try:
                return fn(board,*args)
            finally:
                owner.inside-=1
                owner.empty=None
        return event

    start=WindowedRun.run_window
    def observe(board,*args,**kwargs):
        nonlocal owner
        assert owner is None and not reports and board._native_clock is not None
        port=board.phone_port
        assert port.phone is None and not port.controller.connected and not port.request.is_set()
        ctl=board.irq_controller
        owner=EmptyLines(ctl,shadow)
        try:
            with patch.object(ctl,'pending',owner.pending):
                result=start(board,*args,**kwargs)
            assert port.phone is None and not port.controller.connected and not port.request.is_set()
            assert owner.inside==0 and not owner.changed and owner.hits>0
            reports.append(owner.report())
            return result
        finally:
            owner=None

    with ExitStack() as stack:
        # MMIO handlers are bound by the kernel constructor. WFI may service
        # inputs and latch timers between nested calls to pending().
        for cls,name in ((KernelRun,'read_mmio'),(KernelRun,'write_mmio'),
                         (KernelRun,'wake_from_idle'),(WindowedRun,'poll_devices')):
            stack.enter_context(patch.object(cls,name,wrap(getattr(cls,name))))
        stack.enter_context(patch.object(WindowedRun,'run_window',observe))
        yield reports


def verify_shadow(number):
    # Require a full independent boot with the original poller, including
    # all seven PNGs, before changing the isolated guest's observation path.
    data=audit(number)
    folder=ROOT/('panel'+number)
    summary=json.loads((folder/'current92.json').read_bytes())
    events=json.loads((folder/'events.json').read_bytes())
    assert summary['edition']=='bt-guide' and summary['button']=='current-av'
    assert summary['second']['source']==data['source']
    assert summary['before']==summary['after']==dict(band=129,frequency_khz=94500)
    assert events['shadow'] is True and events['unannounced_changes']==0
    assert events['checks']>events['clean']>events['timer_hits']>0
    assert not any(r['changed'] for r in panels(audit('2'),data)['changes'])
    return data,events


def measure(number,mode,proof=None):
    if not __debug__ or mode not in ('shadow','trial'):
        raise ValueError('explicit offline trial only')
    if mode=='trial':
        if not proof or number==proof:
            raise ValueError('separate successful reference required')
        reference,_=verify_shadow(proof)
    elif proof is not None:
        raise ValueError('shadow takes no reference')
    with trial(mode=='shadow') as reports:
        run(number,'bt-guide')
    result,=reports
    if mode=='trial':
        result['shadow_source']=reference['source']
    print('lines93',result,flush=True)
    with (ROOT/('panel'+number)/'events.json').open('x') as f:
        json.dump(result,f,indent=2)


if __name__=='__main__':
    measure(*sys.argv[1:])
