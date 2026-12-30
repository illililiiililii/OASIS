"""Two isolated Cortex-A8 boards, 32 timer expirations and actual exception returns."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from struct import pack
import subprocess as sp
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns,thread_time_ns
from types import SimpleNamespace

from check96_qemu import ARM,ENTRY,RAM,ROOT,UART,qemu_run,record,validate

COUNT=32
OMAP_TIMER=0x48318000
OMAP_INTC=0x48200000


def payload(d,omap):
    # 512 ticks at 32,768 Hz and 15,625 ticks at 1 MHz both mean 1/64 second.
    init="""
    ldr r6,=0x48318000
    ldr r7,=0x48200000
    mov r1,#32
    str r1,[r7,#0xa8]
    mov r1,#1
    str r1,[r6,#0x1c]
    mov r1,#512
    str r1,[r6,#0x38]
    """ if omap else """
    ldr r6,=0x10011000
    ldr r7,=0x1e000000
    add r0,r7,#4096
    mov r1,#1
    str r1,[r0]
    str r1,[r7]
    mov r1,#255
    str r1,[r7,#4]
    mov r1,#16
    str r1,[r0,#0x104]
    """
    arm="""
    mov r1,#0
    str r1,[r6,#0x28]
    mov r1,#0x41
    str r1,[r6,#0x24]
    """ if omap else """
    ldr r1,=15625
    str r1,[r6]
    mov r1,#0xa3
    str r1,[r6,#8]
    """
    irq,ack,stop,clear,status,eoi=(37,64,36,24,24,72) if omap else (36,12,8,12,20,16)
    source=f""".syntax unified
.cpu cortex-a8
.arm
.text
    b start96
    .space 20
    b irq96
    b .
start96:
    cpsid if
    ldr r1,={ENTRY}
    mcr p15,0,r1,c12,c0,0
    isb
    ldr r4,={UART}
    ldr r5,={RAM}
    mov r8,#0
    mov r9,#0
    {init}
    mov r1,#65
    str r1,[r4]
    cpsie i
again96:
    add r8,r8,#1
    {arm}
wait96:
    cmp r9,r8
    bne wait96
    mrs r1,cpsr
    and r1,r1,#0x9f
    str r1,[r5],#4
    cmp r8,#{COUNT}
    bne again96
    cpsid i
    mov r1,#66
    str r1,[r4]
    b .
irq96:
    ldr r10,[r7,#{ack}]
    ldr r11,[r6,#{status}]
    mov r12,#0
    str r12,[r6,#{stop}]
    mov r12,#1
    str r12,[r6,#{clear}]
    dsb
    str r10,[r5],#4
    str r11,[r5],#4
    ldr r11,[r6,#{status}]
    str r11,[r5],#4
    mrs r11,cpsr
    and r11,r11,#0x9f
    str r11,[r5],#4
    str {'r12' if omap else 'r10'},[r7,#{eoi}]
    add r9,r9,#1
    str r9,[r5],#4
    subs pc,lr,#4
.ltorg
"""
    (d/'irq.s').write_text(source,encoding='ascii')
    for tool,args in [('as',['-o','irq.o','irq.s']),('objcopy',['-O','binary','irq.o','arm.bin'])]:
        sp.run([str(ARM/('arm-none-eabi-'+tool+'.exe')),*args],cwd=d,check=True,
               timeout=15,capture_output=True,creationflags=sp.CREATE_NO_WINDOW)
    expected=b''.join(pack('<6I',irq,1,0,0x92,i,0x13)for i in range(1,COUNT+1))
    return (d/'arm.bin').read_bytes(),expected


def original(raw,expected):
    from check89_live import lab,PINS
    from emulate_gd13my import KernelRun
    from gd13my_block_clock import BlockClock
    from gd13my_mmio import GpTimer,OmapIntc
    from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM
    from unicorn.arm_const import UC_CPU_ARM_CORTEX_A8
    assert lab.file_hash(lab.CLOCK)==PINS[lab.CLOCK]
    cpu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    cpu.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8)
    cpu.mem_map(ENTRY,4096)
    cpu.mem_map(RAM,4096)
    cpu.mem_write(ENTRY,raw)
    k=KernelRun.__new__(KernelRun)
    k.guest_exceptions=SimpleNamespace(prefetch_return=None,vfp_retries={})
    k.irq_poll_at=0
    k.irq_counts=Counter()
    k.virtual_timer=True
    k.next_poll_units=None
    timer=GpTimer(k.clock_ticks)
    k.irq_controller=OmapIntc({37:timer})
    k._native_clock=BlockClock(cpu,k.service_block,lab.CLOCK)
    for base,bank in ((OMAP_TIMER,timer),(OMAP_INTC,k.irq_controller)):
        cpu.mmio_map(base,4096,lambda u,o,n,d:d.read(o,n),bank,lambda u,o,n,v,d:d.write(o,n,v),bank)
    marks=[]
    def serial(u,o,n,v,d):
        t=(perf_counter_ns(),thread_time_ns())
        assert (o,n,v)==(0,4,65+len(marks))
        marks.append(t)
        if v==66:
            cpu.emu_stop()
    cpu.mmio_map(UART,4096,None,None,serial,None)
    cpu.emu_start(ENTRY,ENTRY+len(raw),timeout=10_000_000)
    assert k.irq_counts=={37:COUNT} and k.irq_controller.active is None
    assert not timer.irq_pending() and not k.irq_controller.pending()
    return record(marks,cpu.mem_read(RAM,len(expected)),expected,ticks=k.clock_ticks())


def run(mode):
    if not __debug__ or mode not in ('omap','realview','pair'):
        raise ValueError('offline comparison required')
    validate()
    rows=[]
    for kind in (['omap','realview','realview','omap'] if mode=='pair' else [mode]):
        with TemporaryDirectory(dir=ROOT,prefix='timer96-')as tmp:
            d=Path(tmp)
            raw,expected=payload(d,kind=='omap')
            data=original(raw,expected)if kind=='omap'else qemu_run(d,expected)
            if kind=='realview':
                assert len(data['marker_poll_ms'])==2 and sum(data['marker_poll_ms'])<.05*data['wall_ms']
            else:
                assert data['ticks']>=COUNT*512
            rows.append(dict(board=kind,code=sha256(raw).hexdigest(),
                             verified=sha256(expected).hexdigest(),**data))
    return dict(interrupts_per_run=COUNT,nominal_ms=500,rows=rows)


if __name__=='__main__':
    print(json.dumps(run(*sys.argv[1:]),allow_nan=False,indent=2))
