"""Isolated ARM copy comparison against the pinned SW88 PE and its own memcpy."""
from hashlib import sha256
import json
import os
from pathlib import Path
from statistics import median
import subprocess
from tempfile import TemporaryDirectory
from time import perf_counter_ns, thread_time_ns

from verify_ff16 import (Copy, SOURCE, DST, PARAM, END, N, UC_ARM_REG_R0, UC_ARM_REG_R1,
                         UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_HOOK_CODE, pefile, pack)

REPO = Path(__file__).resolve().parents[1]
SW = REPO.parent/'Workspace/astra88/sw3/stream23/isolated-field-diagnostic-batch'
TRIAL = 0x800000
PIN = 'a1d26bfa8097f483297bb7df3d3369dbb28b486c70fa9bbd082bf8b4cfde199d'


def stage(cpu, copy):
    """Link just the candidate at a disjoint address in this unit test."""
    compiler = Path(os.environ['GD13MY_HOME_CC']).resolve(strict=True)
    with TemporaryDirectory(dir=REPO.parent/'Temp') as tmp:
        source = Path(tmp)/'trial.c'
        elf = source.with_suffix('.elf')
        data = source.with_suffix('.bin')
        source.write_text('#include <stdint.h>\n#define OASIS_PLANE89 1\n'
                          + (REPO/'tests/ff92.inc').read_text('ascii').replace(
                              'static __attribute__((noinline))','__attribute__((noinline))'),encoding='ascii')
        subprocess.run([compiler,'-march=armv4t','-marm','-Os','-ffreestanding','-nostdlib',
                        '-Wall','-Wextra','-Werror','-fno-stack-protector',
                        f'-Wl,-e,ff10_copy,-Ttext={TRIAL:#x},--defsym,memcpy={copy:#x}',
                        source,'-o',elf],cwd=tmp,check=True)
        subprocess.run([compiler.with_name('arm-none-eabi-objcopy.exe'),'-O','binary','-j','.text',elf,data],
                       cwd=tmp,check=True)
        code=data.read_bytes()
        assert 0<len(code)<=4096
        cpu.mem_map(TRIAL,4096)
        cpu.mem_write(TRIAL,code)
        return sha256(code).hexdigest()


def exercise():
    if not __debug__ or Path.cwd()!=REPO:
        raise ValueError('checked PC repository required')
    probe=Copy(SW)
    assert probe.digest==PIN
    u=probe.cpu
    with pefile.PE(str(SW/'i30usb.dll')) as dll:
        copy=dll.OPTIONAL_HEADER.ImageBase+json.loads((SW/'abi.json').read_bytes())[
            'i30usb.dll']['video_function_rvas']['memcpy']
    reference=probe.entry
    digest=stage(u,copy)
    probe.entry=TRIAL
    ptrs=[SOURCE+0x200000*i for i in range(3)]
    guard=b'\xa6'*(N+128)
    params=[800,480,*ptrs,800,400,400]
    faults=0
    for i,value in [(0,801),(1,0),(2,0),(3,0),(4,0),(2,0xfffffffc),(4,0xfffffffc),
                    (2,DST+4),(3,DST+400000),(4,DST+575999),(5,799),(6,399),(7,4097)]:
        bad=params.copy()
        bad[i]=value
        ok,_,out=probe.copy(bad,DST,False)
        assert not ok and out==guard
        faults+=1
    for bad in (0,0xfffffff0,PARAM-500000,PARAM+4):
        ok,_,out=probe.copy(params,bad,False)
        assert not ok and out==guard
        faults+=1
    def run(entry,dst,info=PARAM):
        for r,value in ((UC_ARM_REG_R0,dst),(UC_ARM_REG_R1,info),(UC_ARM_REG_SP,PARAM+0xf000),
                        (UC_ARM_REG_LR,END)):
            u.reg_write(r,value)
        u.emu_start(entry,END)
        assert u.reg_read(UC_ARM_REG_PC)==END
        return u.reg_read(UC_ARM_REG_R0)
    for info in (0,PARAM+1,0xfffffffc,DST):
        assert not run(TRIAL,DST+4,info) and bytes(u.mem_read(DST,N+128))==guard
        faults+=1
    checks=[]
    for strides,off in [((832,416,416),0),((4096,4096,4096),0),((801,401,409),0),
                        ((864,448,448),1),((800,432,400),0),((800,400,400),1),((800,400,400),0)]:
        sources=[p+off for p in ptrs]
        dst=DST+32+off
        expected=bytearray()
        count=0
        for i,(src,pitch) in enumerate(zip(sources,strides,strict=True)):
            w,h=(400,240) if i else (800,480)
            payload=(bytes((j*17+i*51+j//257)&255 for j in range(65536))*31)[:pitch*h]
            u.mem_write(src,payload)
            for y in range(h):
                expected.extend(payload[y*pitch:y*pitch+w])
            count+=1 if w==pitch else h
        checked=guard[:dst-DST]+expected+guard[dst-DST+N:]
        calls=[]
        def record(cpu,pc,size,user):
            assert pc==copy and size==4
            calls[-1]+=1
        h=u.hook_add(UC_HOOK_CODE,record,begin=copy,end=copy)
        u.ctl_flush_tb()
        u.mem_write(PARAM,pack('<8I',800,480,*sources,*strides))
        for fn in (reference,TRIAL):
            calls.append(0)
            u.mem_write(DST,guard)
            assert run(fn,dst)==1 and bytes(u.mem_read(DST,N+128))==checked
        assert calls==[960,count],calls
        u.hook_del(h)
        u.ctl_flush_tb()
        checks.append(dict(pitch=strides,offset=off,calls=calls))
    # Use a new engine for timing. It must never have registered a
    # single-instruction hook, count limit or fault injection.
    old=u
    measured=Copy(SW)
    assert measured.digest==PIN and measured.entry==reference
    u=measured.cpu
    assert stage(u,copy)==digest
    for p,n in zip(ptrs,(384000,96000,96000),strict=True):
        u.mem_write(p,bytes(old.mem_read(p,n)))
    u.mem_write(PARAM,bytes(old.mem_read(PARAM,32)))
    u.mem_write(DST,guard)
    rows=[]
    iterations=48
    for key in 'ABBAABBA':
        fn=reference if key=='A' else TRIAL
        assert run(fn,dst)==1
        t,c=perf_counter_ns(),thread_time_ns()
        for _ in range(iterations):
            assert run(fn,dst)==1
        wall,cpu=perf_counter_ns()-t,thread_time_ns()-c
        assert bytes(u.mem_read(DST,N+128))==checked
        rows.append(dict(which=key,ms=round(wall/1e6/iterations,5),cpu_ms=round(cpu/1e6,4)))
    return dict(reference=PIN,trial=digest,faults=faults,checks=checks,iterations=iterations,
                runs=rows,ms=[median(r['ms'] for r in rows if r['which']==k) for k in 'AB'])


if __name__=='__main__':
    print(json.dumps(exercise(),indent=2,allow_nan=False))
