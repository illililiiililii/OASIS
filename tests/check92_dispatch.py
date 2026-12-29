"""Synthetic, single-owner Win64 ARM trial with a translated clock condition."""
from contextlib import contextmanager
from ctypes import byref,c_int,c_void_p,sizeof
import json
from pathlib import Path
from struct import pack
import sys
from unittest.mock import patch


@contextmanager
def bind(name):
    from check92_engine import check
    from check89_live import PINS,lab
    from gd13my_block_clock import BlockClock
    from unicorn.unicorn_py3.unicorn import uclib
    assert check(name).samefile(uclib._name)
    assert lab.file_hash(lab.CLOCK)==PINS[lab.CLOCK]
    assert sizeof(BlockClock)==40 and [getattr(BlockClock,key).offset for key in
        ('units','service_at','prefetch_pc','watch_vfp','service')]==[0,8,16,24,32]
    if name=='reference1':
        yield
        return
    assert name.startswith('dispatch')
    register=uclib.uc_oasis_bind_clock92
    register.argtypes=(c_void_p,c_void_p,c_void_p)
    register.restype=c_int
    original=BlockClock.__init__
    bound=[]

    def enable(self,cpu,service,library):
        assert Path(library).samefile(lab.CLOCK)
        original(self,cpu,service,library)
        ptr=self.library.gd13my_clock_block
        assert register(cpu._uch,ptr,None)==0
        assert register(cpu._uch,self.library.gd13my_clock_abi,byref(self))==0
        assert register(cpu._uch,ptr,byref(self))==1
        assert register(cpu._uch,ptr,byref(self))==0
        bound.append(True)

    with patch.object(BlockClock,'__init__',enable):
        yield
    assert bound


def test_edges():
    from check89_live import lab
    from gd13my_block_clock import BlockClock,NO_DEADLINE
    from test_engine92 import BASE,engine
    from unicorn import UC_HOOK_BLOCK
    from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_R1
    trace=[]
    for thumb in (False,True):
        u=engine()
        if thumb:
            # adds r1,#1 / subs r0,#1 / bne to first Thumb instruction
            u.mem_write(BASE,pack('<3H',0x3101,0x3801,0xd1fc))
        delta=1 if thumb else 3
        def service(cpu,address,size,_):
            trace.append((address,size,clock.units,cpu.reg_read(UC_ARM_REG_PC),
                          cpu.reg_read(UC_ARM_REG_R1)))
            clock.service_at=NO_DEADLINE
        clock=BlockClock(u,service,lab.CLOCK)
        def run(count=6):
            u.reg_write(UC_ARM_REG_R0,count)
            u.reg_write(UC_ARM_REG_R1,0)
            u.emu_start(BASE|thumb,BASE+(6 if thumb else 12))
            assert u.reg_read(UC_ARM_REG_R1)==count
        clock.service_at=delta*3
        run()
        assert clock.units==delta*6 and trace[-1]==(BASE,6 if thumb else 12,delta*3,BASE,2)
        for watch in ('prefetch_pc','watch_vfp'):
            start=len(trace)
            setattr(clock,watch,BASE if watch=='prefetch_pc' else 1)
            run()
            assert len(trace)==start+6
            setattr(clock,watch,NO_DEADLINE if watch=='prefetch_pc' else 0)
            run()
            assert len(trace)==start+6
        clock.units=NO_DEADLINE-delta+1
        run()
        assert clock.units==5*delta
        other=[]
        u.hook_add(UC_HOOK_BLOCK,lambda *args:other.append(clock.units))
        u.ctl_flush_tb()
        run()
        assert other==[i*delta for i in range(6,12)]
    return trace


def main():
    from check92_engine import compare,sample,ROOT
    if not __debug__ or Path.cwd()!=ROOT.parents[2]/'Repo':
        raise ValueError('offline lab only')
    args=sys.argv[1:]
    if not args:
        return compare(('reference1','dispatch1'),module='check92_dispatch')
    if len(args)==2:
        name,number=args
        if name!='dispatch1' or not number.isdecimal() or not number.isascii() or int(number)<10:
            raise ValueError('isolated new comparison required')
        from check92_current import run
        from check92_panel_report import audit
        from oasis92_preference import LocalThread
        assert LocalThread().masks()==(0xf00,4095)
        with bind(name):
            run(number,'bt-guide')
        return dict(engine=name,source=audit(number)['source'])
    name,=args
    with bind(name):
        trace=test_edges()
        result=sample(name)
    result['edges']=trace
    return result


if __name__=='__main__':
    print(json.dumps(main(),indent=2,allow_nan=False))
