"""Native IRQ candidate. Never load into an existing process or an attached desktop."""
from contextlib import contextmanager,ExitStack
import ctypes as c
from functools import wraps
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch

import emulate_gd13my as emu
from gd13my_block_clock import BlockClock
from gd13my_mmio import GpTimer,OmapIntc,READ_U32
from unicorn.arm_const import UC_ARM_REG_CPSR
from unicorn.unicorn_py3.unicorn import uclib
from view_gd13my import WindowedRun
from check92_current import ROOT,run,audit,panels
from check93_events import verify_shadow

DLL=ROOT/'irq94b1/irq94.dll'
PIN='ad995e85e12135d32c3ecb70a1350b150a5d4e0893a48071912705163ce5f3e9'
SOURCE='d5a97b8d2283328afa1f09c8c4e82821bab00af051e521fbeefc9cbcd390a1d6'


class Gate(c.Structure):
    _fields_=[(key,ctype) for ctype,names in (
        (c.c_void_p,'clock cpu fallback read'),
        (c.c_uint64,'irq io epoch rate hz checked negative masked crossings'),
        (c.c_uint32,'reg counter previous match running compare armed dirty shadow predicted')
    ) for key in names.split()]


def library():
    src=Path(__file__).with_name('irq94.c')
    if (not __debug__ or DLL.resolve()!=DLL or sha256(DLL.read_bytes()).hexdigest()!=PIN or
            sha256(src.read_bytes().replace(b'\r\n',b'\n')).hexdigest()!=SOURCE):
        raise ValueError('review x64 comparison module')
    lib=c.CDLL(str(DLL))
    lib.begin94.argtypes=(c.POINTER(Gate),c.c_size_t,c.c_size_t)
    lib.finish94.argtypes=(c.POINTER(Gate),)
    return lib


class Owner:
    def __init__(self,board,shadow):
        self.board=board
        self.clock=board._native_clock
        self.ctl=board.irq_controller
        self.timer=self.ctl.sources[37]
        if (type(self.clock) is not BlockClock or type(self.ctl) is not OmapIntc or
                'pending' in vars(self.ctl) or type(self.timer) is not GpTimer or
                sum(isinstance(x,GpTimer) for x in self.ctl.sources.values())!=1):
            raise ValueError('unmodified .061 board required')
        self.pending=self.ctl.pending
        self.state=Gate(clock=c.addressof(self.clock),cpu=c.cast(board.cpu._uch,c.c_void_p),
                        read=c.cast(uclib.uc_reg_read,c.c_void_p),reg=UC_ARM_REG_CPSR,
                        rate=emu.VIRTUAL_CPU_UNITS_PER_SECOND,hz=emu.TIMER_HZ,shadow=shadow)
        self.verified=self.enabled=self.entries=0
        self.inside=0
        self.empty=False

    def sync(self):
        g=self.state
        if g.dirty:
            # Publish all side effects before a Python observer can see them.
            self.timer.previous=g.previous
            self.board.irq_poll_at=g.irq
            self.board._service_at=self.clock.service_at
            g.dirty=0

    def invalidate(self):
        self.sync()
        self.state.armed=0
        self.empty=False

    def observe(self):
        self.sync()
        actual=self.pending()
        self.empty=not actual and not self.inside
        return actual

    def arm(self):
        b,t,g=self.board,self.timer,self.state
        if (not self.empty or self.inside or self.ctl.active is not None or
                t.data[0x18]&1 or b.next_poll_units is None or b.irq_poll_at>=b.next_poll_units):
            return
        if g.rate!=emu.VIRTUAL_CPU_UNITS_PER_SECOND or g.hz!=emu.TIMER_HZ:
            raise AssertionError('changed clock')
        g.irq,g.io=b.irq_poll_at,b.next_poll_units
        g.counter=READ_U32(t.data,0x28)[0]
        g.previous=t.previous
        g.compare=(t.data[0x24]&0x41)==0x41
        g.match=READ_U32(t.data,0x38)[0]
        g.running=t.epoch is not None
        g.epoch=t.epoch or 0
        g.armed=1
        self.enabled+=1

    def service(self,original,*args):
        g=self.state
        self.entries+=1
        if g.predicted:
            assert g.shadow and g.armed and not g.dirty
            g.predicted=0
            self.empty=False
            original(self.board,*args)
            assert self.ctl.active is None and self.timer.previous==g.previous
            assert self.board.irq_poll_at==g.irq and self.board.next_poll_units==g.io
            assert self.clock.service_at==self.board._service_at==min(g.irq,g.io)
            assert not self.timer.data[0x18]&1 and g.armed
            self.verified+=1
            return
        self.invalidate()
        original(self.board,*args)
        self.arm()

    def report(self):
        g=self.state
        assert self.inside==g.dirty==g.predicted==0 and g.checked==g.negative+g.crossings
        assert g.negative>0 and self.verified==(g.negative if g.shadow else 0)
        return dict(shadow=bool(g.shadow),dll=PIN,enabled=self.enabled,entries=self.entries,
                    evaluated=g.checked,masked=g.masked,negative=g.negative,crossings=g.crossings,
                    verified=self.verified)


@contextmanager
def trial(shadow):
    lib=library()
    owner=None
    reports=[]
    base=emu.KernelRun.service_block
    start=WindowedRun.run_window

    def service(board,*args):
        if owner is None:
            return base(board,*args)
        assert board is owner.board
        owner.service(base,*args)

    def change(fn):
        @wraps(fn)
        def boundary(board,*args):
            if owner is None:
                return fn(board,*args)
            owner.invalidate()
            owner.inside+=1
            try:
                return fn(board,*args)
            finally:
                owner.inside-=1
                owner.invalidate()
        return boundary

    def observe(board,*args,**kwargs):
        nonlocal owner
        port=board.phone_port
        assert owner is None and not reports
        assert port.phone is None and not port.controller.connected and not port.request.is_set()
        owner=Owner(board,shadow)
        g=owner.state
        if not lib.begin94(c.byref(g),c.sizeof(g),c.sizeof(BlockClock)):
            raise ValueError('unavailable native observer')
        try:
            with patch.object(owner.ctl,'pending',owner.observe):
                result=start(board,*args,**kwargs)
            owner.invalidate()
            assert port.phone is None and not port.controller.connected and not port.request.is_set()
            reports.append(owner.report())
            return result
        finally:
            if not lib.finish94(c.byref(g)):
                raise RuntimeError('native observer cleanup failed')
            owner=None

    with ExitStack() as stack:
        for cls,name in ((emu.KernelRun,'read_mmio'),(emu.KernelRun,'write_mmio'),
                         (emu.KernelRun,'wake_from_idle'),(WindowedRun,'poll_devices')):
            stack.enter_context(patch.object(cls,name,change(getattr(cls,name))))
        stack.enter_context(patch.object(emu.KernelRun,'service_block',service))
        stack.enter_context(patch.object(WindowedRun,'run_window',observe))
        yield reports


def main(number,mode,prior=None):
    if not __debug__ or mode not in ('shadow','trial') or not number.isdecimal() or int(number)<13:
        raise ValueError('offline PC50 trial only')
    verify_shadow('11')
    if mode=='trial':
        assert prior and prior.isdecimal() and prior!=number
        proof=json.loads((ROOT/('panel'+prior)/'gate94.json').read_bytes())
        ref=audit(prior)
        assert proof['dll']==PIN and proof['source']==ref['source'] and proof['shadow']
        assert proof['verified']==proof['negative']>0 and proof['crossings']>0
        assert not any(r['changed'] for r in panels(audit('2'),ref)['changes'])
    else:
        assert prior is None
    with trial(mode=='shadow') as reports:
        run(number,'bt-guide')
    result,=reports
    result.update(source=audit(number)['source'],reference=prior)
    with (ROOT/('panel'+number)/'gate94.json').open('x') as f:
        json.dump(result,f,indent=2)
    print('gate94',result,flush=True)


if __name__=='__main__':
    main(*sys.argv[1:])
