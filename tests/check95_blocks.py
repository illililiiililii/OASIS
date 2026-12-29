"""Count ARM block visits by PC and size in a disconnected PC50. No clock changes."""
import ctypes as c
from hashlib import sha256
import json
import os
from pathlib import Path
from struct import iter_unpack,pack
import sys
from unittest.mock import patch

import gd13my_block_clock as clock

WORK=Path(__file__).resolve().parents[2]/'Workspace/astra92'
PROBE=WORK/'engine/blocks1/blocks95.dll'
PIN='e32d14b37bb48a76ddf0eebd7ccac3ab0fc1c280c04f4c551749aafd437e4cda'
ORIGINAL=Path('D:/gd13my-h264-neon/build/gd13my-block-clock.dll')
CLOCK='de47267a41d852c35871f4c6b45e0b4e4789f7e4c1915a2f584126e0540656e5'
N=1<<19


class Observed(c.CDLL):
    def __init__(self,name):
        assert Path(name).resolve()==ORIGINAL.resolve() and sha256(ORIGINAL.read_bytes()).hexdigest()==CLOCK
        super().__init__(name)
        assert sha256(PROBE.read_bytes()).hexdigest()==PIN
        dll=self.observer=c.CDLL(str(PROBE))
        dll.start95.argtypes=[c.c_void_p]
        dll.read95.argtypes=[c.c_void_p,c.c_void_p,c.c_uint32]
        assert dll.start95(self.gd13my_clock_block)==1
        self.gd13my_clock_block=dll.block95


def read(cpu,timer):
    target=c.create_string_buffer(32*N)
    probe=timer.library.observer
    assert probe.read95(cpu._uch,target,N)
    return target


def records(array):
    result={}
    for key,count,units,loops in iter_unpack('<4Q',array):
        if count:
            assert key not in result and loops<count and units==(key&0xffffffff)//4*count
            result[key]=(count,units,loops)
    return result


def summarize(current,before):
    assert before.keys()<=current.keys()
    rows=[]
    for k,(visits,units,loops) in current.items():
        b,u,l=before.get(k,(0,0,0))
        assert visits>=b and units>=u and loops>=l
        if visits>b:
            rows.append(dict(pc=f'{k>>32:08x}',size=k&0xffffffff,visits=visits-b,units=units-u,loops=loops-l))
    assert rows
    total={name:sum(r[name] for r in rows) for name in ('visits','units','loops')}
    tops={name:sorted(rows,key=lambda r:r[name],reverse=True)[:10] for name in ('visits','units','loops')}
    return dict(distinct=len(rows),total=total,top=tops)


def smoke():
    from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM
    from unicorn.arm_const import UC_ARM_REG_R0
    expected=None
    for lib in (c.CDLL,Observed):
        cpu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
        cpu.mem_map(0x10000,4096)
        cpu.mem_write(0x10000,pack('<2I',0xe2500001,0x1afffffd))
        events=[]
        def service(emu,pc,size,data):
            events.append((pc,size,timer.units,emu.reg_read(UC_ARM_REG_R0)))
            timer.service_at=timer.units+127
        with patch.object(clock,'CDLL',lib):
            timer=clock.BlockClock(cpu,service,ORIGINAL)
        for n in (1,100000,197):
            cpu.reg_write(UC_ARM_REG_R0,n)
            cpu.emu_start(0x10000,0x10008)
            assert cpu.reg_read(UC_ARM_REG_R0)==0
        if expected is None:
            expected=(events,timer.units)
        else:
            assert (events,timer.units)==expected
            stats=summarize(records(read(cpu,timer)),{})
            assert stats['total']['units']==timer.units and stats['total']['loops']>=100195
            print(len(events),stats,flush=True)


def panel(number):
    if not number.isdecimal() or int(number)<18:
        raise ValueError('fresh offline panel required')
    from check92_current import run,Current,audit
    from view_gd13my import WindowedRun
    from check92_panel import STEPS
    native=WindowedRun.run_window
    begin=Current.start
    raw=[]
    def test(guest,*args,**kwargs):
        assert guest.phone_port.phone is None and not guest.phone_port.controller.connected
        assert isinstance(guest._native_clock.library,Observed)
        try:
            return native(guest,*args,**kwargs)
        finally:
            raw.append(read(guest.cpu,guest._native_clock))
    def stage(owner,guest,*args):
        if not owner.runs:
            raw.append(read(guest.cpu,guest._native_clock))
        return begin(owner,guest,*args)
    with patch.object(clock,'CDLL',Observed),patch.object(WindowedRun,'run_window',test),patch.object(Current,'start',stage):
        run(number,'bt-guide')
    boot,all_steps=map(records,raw)
    data=audit(number)
    out=dict(engine='installed',probe=PIN,clock=CLOCK,steps=STEPS,source=data['source'],
             boot=summarize(boot,{}),menus=summarize(all_steps,boot))
    with (WORK/('panel'+number)/'blocks95.json').open('x') as f:
        json.dump(out,f,indent=2,allow_nan=False)


if __name__=='__main__':
    if not __debug__ or 'LIBUNICORN_PATH' in os.environ:
        raise ValueError('fresh offline process required')
    arg,=sys.argv[1:]
    smoke() if arg=='smoke' else panel(arg)
