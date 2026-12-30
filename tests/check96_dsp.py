"""Offline C64x+ producer semantics. No real DSP binding, MMIO, mailbox or DMA."""
from hashlib import sha256
import json
from pathlib import Path
from struct import pack,unpack
from random import Random

import av
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_SP,UC_ARM_REG_LR,UC_ARM_REG_PC
from oasis_pages26_arm import compile_probe
from pc92_color import uyvy
from sps15 import packets
from verify_ce_vid1_matrix import decoder,planar_bytes

INPUT=0x100080
OUTPUT=0x200080
SIZE=800*480*3//2
BYTES=800*480*2
STATE=0x40100
MSG=0x40000
END=0x2f000
SOURCE=r"""
#define OASIS_PACK96_REFERENCE 1
#define OASIS_PUBLISH_COMPILE_ONLY 1
#include "../../dsp/oasis_i420_band.h"
volatile const uint32_t oasis_licfg0=0x8000, oasis_ddr_probe_mar=0;
volatile const uint32_t oasis_ddr_probe=0x12345678, oasis_l2wiwc=0;
__attribute__((noinline)) void oasis_cache_wbinv_wait(uint32_t a, uint32_t n, unsigned w)
{
    volatile uint32_t *log=(volatile uint32_t *)0x40200;
    unsigned i=(*log)++;
    if (i<3) { log[3*i+1]=a; log[3*i+2]=n; log[3*i+3]=w; }
}
unsigned probe(void)
{
    volatile uint32_t *m=(volatile uint32_t *)0x40000;
    m[8]=(uintptr_t)&oasis_licfg0;
    m[9]=(uintptr_t)&oasis_ddr_probe_mar;
    m[10]=(uintptr_t)&oasis_ddr_probe;
    m[11]=(uintptr_t)&oasis_l2wiwc;
    m[12]=(uintptr_t)&oasis_cache_wbinv_wait;
    return oasis_render96((OasisProducer *)m[0],m[1],m[2],m[3],m[4],m[5]);
}
"""


def run():
    if not __debug__:
        raise ValueError('full producer checks required')
    cpu,entry=compile_probe(SOURCE,flags=('-std=c99',))
    cpu.mem_map(MSG,4096)
    for base in (INPUT,OUTPUT):
        cpu.mem_map(base-128,0x100000)
    def invoke(state=STATE,src=INPUT,n=SIZE,dst=OUTPUT,cap=BYTES,expected=0x12345678):
        cpu.mem_write(MSG,pack('<6I',state,src,n,dst,cap,expected))
        cpu.reg_write(UC_ARM_REG_LR,END)
        cpu.reg_write(UC_ARM_REG_SP,0x2e000)
        cpu.emu_start(entry,END,count=30_000_000)
        assert cpu.reg_read(UC_ARM_REG_PC)==END
        return cpu.reg_read(UC_ARM_REG_R0)
    def word(addr):
        return unpack('<I',cpu.mem_read(addr,4))[0]
    def setword(addr,value):
        cpu.mem_write(addr,pack('<I',value))
    assert not invoke(state=0)
    cfg,mar,probe,busy,callback=unpack('<5I',cpu.mem_read(MSG+32,20))
    assert all(0x10000<=p<0x2f000 for p in (cfg,mar,probe,busy,callback))
    guard=b'\xad'*128
    blank=b'\x55'*BYTES
    cpu.mem_write(OUTPUT-128,guard+blank+guard)
    invalid=[dict(state=p) for p in (0,STATE+1,INPUT,OUTPUT,0xfffffffc)]+[
        dict(src=0),dict(src=INPUT+1),dict(src=OUTPUT-128),dict(src=0xffffff80),
        dict(dst=0),dict(dst=INPUT+128),dict(dst=OUTPUT+4),dict(dst=0xffffff80),
        dict(n=SIZE-1),dict(n=SIZE+1),dict(cap=BYTES-1),dict(cap=BYTES+128),dict(expected=0)]
    for case in invalid:
        assert not invoke(**case) and not word(STATE)
    for address,value in ((cfg,0),(mar,1),(busy,1),(STATE,1),(STATE,OUTPUT)):
        old=word(address)
        setword(address,value)
        assert not invoke() and word(address)==value
        setword(address,old)
    assert cpu.mem_read(OUTPUT-128,BYTES+256)==guard+blank+guard and not word(MSG+512)
    def on_cache(c,pc,size,_):
        assert pc==callback and word(STATE)==1
        assert c.mem_read(OUTPUT-128,BYTES+256)==guard+image+guard
        calls.append(pc)
        if len(calls)==fail:
            setword(fault,1)
    cpu.hook_add(UC_HOOK_CODE,on_cache,begin=callback,end=callback)
    digest=sha256()
    ref=decoder()
    frames=[planar_bytes(frame) for p in packets(31,30,4) for frame in ref.decode(av.Packet(p))]
    assert len(frames)==4
    frames.extend([bytes(SIZE),b'\xff'*SIZE,Random(96).randbytes(SIZE)])
    for raw in frames:
        assert len(raw)==SIZE
        image=uyvy(raw)
        digest.update(image)
        cpu.mem_write(INPUT-128,guard+raw+guard)
        cpu.mem_write(OUTPUT-128,guard+blank+guard)
        setword(MSG+512,0)
        calls,fail=[],0
        assert invoke()==1 and len(calls)==3 and not word(STATE)
        assert cpu.mem_read(INPUT-128,SIZE+256)==guard+raw+guard
        assert cpu.mem_read(OUTPUT-128,BYTES+256)==guard+image+guard
        assert word(MSG+512)==3
        for i in range(3):
            assert unpack('<3I',cpu.mem_read(MSG+516+12*i,12))==(OUTPUT+256000*i,256000,1)
    poisons=0
    for fault in (busy,mar,probe):
        for fail in (1,2,3):
            original=word(fault)
            calls=[]
            setword(MSG+512,0)
            assert not invoke() and word(STATE)==1
            assert len(calls)==(3 if fault==probe else fail)
            setword(fault,original)
            assert not invoke() and word(STATE)==1
            setword(STATE,0) # only the synthetic fixture starts another isolated case
            poisons+=1
    return dict(physical=False,compiler='ARM GNU, reference intrinsic semantics',
                source=sha256((Path(__file__).resolve().parents[1]/'src/dsp/oasis_i420_band.h').read_bytes().replace(b'\r\n',b'\n')).hexdigest(),
                frames=len(frames),decoded=4,compared_bytes=len(frames)*BYTES,output=digest.hexdigest(),
                invalid=len(invalid)+5,quarantines=poisons,cache_calls_per_frame=3)


if __name__=='__main__':
    print(json.dumps(run(),indent=2,allow_nan=False))
