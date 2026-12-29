"""Compare every Y, U, V combination against the exact ARM SW88 color function."""
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
from build_ff10 import arithmetic92,compact92
from statistics import median
from time import perf_counter_ns
import numpy as np
import pefile
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,
                                UC_ARM_REG_SP,UC_ARM_REG_LR,UC_ARM_REG_PC)
from check92_bulk import SW, PIN, Copy, SOURCE, END, PARAM
from pc92_color import WIDTH,HEIGHT,Y,BGRA,convert

TARGET = SOURCE + 0x200000


def colors(first):
    # One sample per 2x2 cell. The four luma values cover consecutive
    # quarters of the luma range at fixed chroma.
    g = (np.arange(Y//4,dtype=np.uint32)+first) % (1<<22)
    luma = np.empty((HEIGHT//2,2,WIDTH//2,2),np.uint8)
    for k in range(4):
        luma[:,k//2,:,k%2] = (g >> 16).reshape(HEIGHT//2,WIDTH//2) + k*64
    return luma.tobytes()+(g>>8).astype('u1').tobytes()+g.astype('u1').tobytes()


def fallback(cpu):
    root=Path(__file__).resolve().parents[1]
    compiler=Path(os.environ['GD13MY_HOME_CC']).resolve(strict=True)
    trial=0x800000
    with TemporaryDirectory(dir=root.parent/'Temp') as tmp:
        src=Path(tmp)/'fallback.c'
        src.write_bytes((root/'src/ce/ce_aa_bgra.h').read_bytes())
        arithmetic92(src)
        compact92(src)
        elf=src.with_suffix('.elf')
        out=src.with_suffix('.bin')
        subprocess.run([compiler,'-march=armv4t','-marm','-Os','-ffreestanding','-nostdlib',
                        '-Wall','-Wextra','-Werror','-fno-stack-protector',
                        f'-Wl,-e,i30_bgra_blocks,-Ttext={trial:#x}',src,'-o',elf],cwd=tmp,check=True)
        subprocess.run([compiler.with_name('arm-none-eabi-objcopy.exe'),'-O','binary','-j','.text',elf,out],
                       cwd=tmp,check=True)
        from elftools.elf.elffile import ELFFile
        with elf.open('rb') as stream:
            obj=ELFFile(stream)
            entry=obj.header.e_entry
            fn,=obj.get_section_by_name('.symtab').get_symbol_by_name('i30_bgra_blocks')
            assert entry==fn['st_value'] and entry>=trial
        code=out.read_bytes()
    assert 0<len(code)<=4096
    cpu.mem_map(trial,4096)
    cpu.mem_write(trial,code)
    return entry


def verify():
    reference=Copy(SW)
    if not __debug__ or reference.digest!=PIN:
        raise ValueError('pinned PC image required')
    with pefile.PE(str(SW/'i30usb.dll')) as pe:
        start=pe.OPTIONAL_HEADER.ImageBase+json.loads((SW/'abi.json').read_bytes())[
            'i30usb.dll']['video_function_rvas']['i30_bgra_blocks']
    u=reference.cpu
    from color92_pc import native
    windows=native()
    arm=fallback(u)
    digest=sha256()
    runs=[]
    for i in range(0,1<<22,Y//4):
        raw=colors(i)
        u.mem_write(SOURCE,raw)
        u.mem_write(TARGET-32,b'\x5a'*(BGRA+64))
        for r,x in ((UC_ARM_REG_R0,WIDTH),(UC_ARM_REG_R1,HEIGHT),(UC_ARM_REG_R2,SOURCE),
                    (UC_ARM_REG_R3,TARGET),(UC_ARM_REG_SP,PARAM+0xf000),(UC_ARM_REG_LR,END)):
            u.reg_write(r,x)
        t=perf_counter_ns()
        u.emu_start(start,END)
        b=perf_counter_ns()
        assert u.reg_read(UC_ARM_REG_PC)==END
        now=perf_counter_ns()
        candidate=convert(raw)
        end=perf_counter_ns()
        fast=windows(raw)
        finished=perf_counter_ns()
        assert len(candidate)==BGRA and candidate==fast
        assert u.mem_read(TARGET-32,BGRA+64)==b'\x5a'*32+candidate+b'\x5a'*32
        assert u.mem_read(SOURCE,len(raw))==raw
        u.mem_write(TARGET-32,b'\x3c'*(BGRA+64))
        for r,x in ((UC_ARM_REG_R0,WIDTH),(UC_ARM_REG_R1,HEIGHT),(UC_ARM_REG_R2,SOURCE),
                    (UC_ARM_REG_R3,TARGET),(UC_ARM_REG_SP,PARAM+0xf000),(UC_ARM_REG_LR,END)):
            u.reg_write(r,x)
        u.emu_start(arm,END)
        assert u.reg_read(UC_ARM_REG_PC)==END
        observed=u.mem_read(TARGET-32,BGRA+64)
        wanted=b'\x3c'*32+candidate+b'\x3c'*32
        if observed!=wanted:
            pos=next(j for j,(p,q) in enumerate(zip(observed,wanted,strict=True)) if p!=q)
            raise AssertionError((hex(arm),i,pos,observed[pos],wanted[pos]))
        assert u.mem_read(SOURCE,len(raw))==raw
        digest.update(candidate)
        runs.append([round((b-t)/1e6,4),round((end-now)/1e6,4),round((finished-end)/1e6,4)])
    assert len(runs)==44
    return dict(frames=len(runs),pixels=Y*len(runs),unique=1<<24,compact_arm_fallback_matches=len(runs),
                reference=reference.digest,bgra=digest.hexdigest(),columns=['ARM','numpy','SSE2'],
                median_ms=[median(g[1:]) for g in zip(*runs)],timing_ms=runs)


if __name__=='__main__':
    print(json.dumps(verify(),indent=2,allow_nan=False))
