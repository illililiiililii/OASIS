"""Read-only lab comparison of a Win64 scheduler hint with the same clock and IRQ trace."""
from contextlib import ExitStack
import json
from statistics import median
from struct import pack
from time import thread_time_ns,perf_counter_ns

from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R5
from test_dispatch91 import Sample
from test_sources92 import board
from gd13my_block_clock import BlockClock
from oasis92_preference import LocalThread,request
from oasis92_sources import packed_sources


def evaluate(mode,driver,n,*,short_reads=False):
    from check89_live import lab,PINS
    assert lab.file_hash(lab.CLOCK)==PINS[lab.CLOCK]
    assert not driver.read() and not driver.read(True)
    guest=Sample(False)
    engine=guest.cpu
    guest._native_clock=BlockClock(engine,guest.service_block,lab.CLOCK)
    code=pack('<8I',0xe5912000,0xe2822001,0xe5812000,0xe0233002,
              0xe0844003,0xe2855003,0xe2500001,0x1afffff7)
    engine.mem_map(0x10000,8192)
    engine.mem_write(0x10000,code)
    engine.reg_write(UC_ARM_REG_R0,n)
    engine.reg_write(UC_ARM_REG_R1,0x11000)
    with ExitStack() as stack:
        controller=stack.enter_context(board())
        controller.sources[37]=guest.timer
        guest.timer.write(0x38,4,0xffffffff)
        guest.irq_controller=controller
        if short_reads:
            from oasis89_cp import address_registers, scalar_registers, scalar_writes
            stack.enter_context(address_registers(engine))
            if short_reads=='native':
                from check92_regs import registers
                stack.enter_context(registers(engine))
            else:
                assert short_reads is True
                stack.enter_context(scalar_registers(engine,short_reads=True))
            stack.enter_context(scalar_writes(engine))
        else:
            guest.install(stack)
        if mode!='normal':
            assert len(stack.enter_context(packed_sources(controller)))==10
        ids=stack.enter_context(request(driver)) if mode=='preferred' else ()
        if mode=='preferred' and not ids:
            raise ValueError('two fast cores required')
        start,cpu=perf_counter_ns(),thread_time_ns()
        engine.emu_start(0x10000,0x10000+len(code))
        elapsed,cost=perf_counter_ns()-start,thread_time_ns()-cpu
        assert driver.read()==ids and not driver.read(True)
        assert engine.reg_read(UC_ARM_REG_R0)==0 and engine.reg_read(UC_ARM_REG_R2)==n
        assert engine.reg_read(UC_ARM_REG_R5)==n*3 and engine.mem_read(0x11000,4)==pack('<I',n)
        assert guest.clock_units==n*8 and guest.devices_polled
        state=guest.state()
    assert not driver.read() and not driver.read(True)
    return state,dict(mode=mode,cpus=len(ids),cpu_ms=round(cost/1e6,4),ms=round(elapsed/1e6,4),
                      million_instructions_per_s=round(n*8e3/elapsed,4))


def report():
    driver=LocalThread()
    if driver.masks()!=(4095,4095):
        raise ValueError('unrestricted lab process required')
    n=2_000_000
    rows=[]
    ref=None
    names=('normal','packed','preferred')
    for idx in (0,1,2,2,1,0,1,2,0,0,2,1):
        state,result=evaluate(names[idx],driver,n)
        if ref is None:
            ref=state
        assert ref==state and driver.masks()==(4095,4095)
        rows.append(result)
    return dict(instructions=n*8,device_polls=ref[11],medians={mode:{
        key:round(median(r[key] for r in rows if r['mode']==mode),4)
        for key in ('cpu_ms','ms','million_instructions_per_s')} for mode in names},rows=rows)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('checks required')
    print(json.dumps(report(),allow_nan=False,indent=2))
