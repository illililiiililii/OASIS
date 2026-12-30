"""Differential ARM caller, including synchronous copy, busy and STOP."""
import json
from pathlib import Path
from random import Random
import struct
import subprocess
from tempfile import TemporaryDirectory
from test_ce_audio_preemption import CC,ROOT,Uc,UC_ARCH_ARM,UC_MODE_ARM
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_CPSR,UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_SP,UC_ARM_REG_PC

Q,SCRATCH,DEST,END=0x200000,0x220000,0x240000,0xfe000
N=3840
POISON=b'\xa7'*(N+16)
PCM=Random(204).randbytes(N)
MAX=(1<<64)-1


def build(borrow):
    with TemporaryDirectory() as tmp:
        elf=Path(tmp)/'probe.elf'
        raw=elf.with_suffix('.bin')
        flags=['-DBORROW204'] if borrow else []
        fixture=ROOT/'tests/ce_borrow204.c'
        if not borrow:
            # Use the original header, including its own ticket issuance.
            header=Path(tmp)/'ce_pcm_queue.h'
            header.write_bytes(subprocess.check_output(
                ['git','cat-file','blob','637a8d85:src/ce/experiments/ce_pcm_queue.h'],cwd=ROOT))
            code=fixture.read_text(encoding='ascii')
            assert code.count('../src/ce/experiments/ce_pcm_queue.h')==1
            fixture=Path(tmp)/'ce_borrow204.c'
            fixture.write_text(code.replace('../src/ce/experiments/ce_pcm_queue.h','ce_pcm_queue.h'),
                               encoding='ascii',newline='\n')
        subprocess.run([CC,'-mcpu=cortex-a8','-marm','-Os','-ffunction-sections','-fdata-sections',
                        '-fshort-wchar','-nostartfiles','-Wl,--gc-sections,-e,exercise,-Ttext=0x10000',
                        *flags,fixture,'-o',elf],check=True)
        subprocess.run([CC.with_name('arm-none-eabi-objcopy.exe'),'-O','binary',elf,raw],check=True)
        return struct.unpack_from('<I',elf.read_bytes(),24)[0],raw.read_bytes()


def case(code,borrow,n,mode=0,*,music=0,generation=10,active=0,invalid=False):
    entry,binary=code
    u=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    u.mem_map(0x10000,0x100000)
    u.mem_write(0x10000,binary)
    u.mem_map(Q,0x50000)
    def state(length,g,owner):
        return bytes([77])*N+PCM+struct.pack('<IIQIII',music,length,g,owner,0,1)
    initial=state(n,generation,active)
    u.mem_write(Q,initial)
    for p in (SCRATCH,DEST):u.mem_write(p,POISON)
    for reg,v in ((UC_ARM_REG_R0,Q),(UC_ARM_REG_R1,mode),(UC_ARM_REG_SP,0xff000),(UC_ARM_REG_LR,END)):
        u.reg_write(reg,v)
    measured=0
    if n==768 and not invalid:
        def count(cpu,addr,width,ctx):
            nonlocal measured
            assert width==4 or (width==2 and cpu.reg_read(UC_ARM_REG_CPSR)&32), (addr,width)
            measured+=1
        u.hook_add(UC_HOOK_CODE,count)
    u.emu_start(entry,END,count=500000)
    assert u.reg_read(UC_ARM_REG_PC)==END and u.reg_read(UC_ARM_REG_R0)==(10 if invalid else 0)
    expected=initial if invalid else state(n if mode==1 else 0,generation+1,0)
    assert u.mem_read(Q,len(initial))==expected
    used=0 if invalid or mode else n
    assert u.mem_read(DEST,len(POISON))==PCM[:used]+POISON[used:]
    scratch=POISON if borrow or invalid else PCM[:n]+bytes(N-n)+POISON[N:]
    assert u.mem_read(SCRATCH,len(POISON))==scratch
    return measured


def exercise():
    totals=[]
    for borrow in (False,True):
        image=build(borrow)
        counts=[]
        for n in range(192,N,192):
            for mode in range(3):
                num=case(image,borrow,n,mode)
                if n==768:counts.append(num)
        case(image,borrow,192,generation=MAX-1)
        for fields in (dict(active=1),dict(generation=MAX)):
            case(image,borrow,192,invalid=True,**fields)
        if borrow:
            for n in (0,1,4,191,193,3836,3840,3844,0xffffffff):
                case(image,borrow,n,invalid=True)
            for music in (4,3840,3844):
                case(image,borrow,768,music=music,invalid=True)
        totals.append(counts)
    assert all(0<b<a for a,b in zip(*totals,strict=True))
    print(json.dumps(dict(physical=False,component_only=True,intervals_ms=[1,19],
                     outcomes=['accept','refuse','preempt'],baseline=totals[0],borrow=totals[1],
                     measured_bytes=768,compared=60,extra_negative=12),indent=2))


if __name__=='__main__':
    if not __debug__:raise RuntimeError('enabled checks required')
    exercise()
