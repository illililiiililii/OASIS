"""Count source load requests per pair and compare every existing producer case."""
from contextlib import ExitStack
from itertools import product
import json
from pathlib import Path
from random import Random
from struct import pack, unpack
from unittest.mock import patch

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP, UC_ARM_REG_PC, UC_ARM_REG_R0

import check99_dsp as suite
from check96_dsp import compile_probe, MSG, END, OUTPUT
from check96_dsp_pitch import BASES

FLAG = '-DOASIS_PACK100_ALIGNED'
ROWS = """
#define OASIS_PACK96_REFERENCE 1
#define OASIS_PUBLISH_COMPILE_ONLY 1
#include "../../dsp/oasis_i420_band.h"
void probe(void) {
    volatile uint32_t *m=(volatile uint32_t *)0x40000;
    m[0]=(uintptr_t)oasis_sample97;
#ifdef OASIS_PACK100_ALIGNED
    m[1]=(uintptr_t)oasis_double100;
#ifdef OASIS_PACK138_WINDOW
    m[8]=(uintptr_t)oasis_unaligned138;
#endif
#endif
    if (m[2]) oasis_rows96((void *)m[2],(void *)m[3],(void *)m[4],(void *)m[5],m[6],m[7]);
}
"""


def trace(aligned,*,group_luma=False,group_chroma=False,crop=0,window=False):
    assert type(crop)==int and 0<=crop<=14 and not crop%2
    flags=('-std=c99','-fno-inline','-fno-ipa-cp','-fno-ipa-sra')
    if group_luma:
        assert aligned
        flags+=('-DOASIS_PACK101_LUMA',)
    if group_chroma:
        assert group_luma
        flags+=('-DOASIS_PACK124_CHROMA',)
    if window:
        assert group_chroma
        # Keep distinct ARM reference readers observable even when both
        # compile to identical byte semantics. Never alter target flags.
        flags+=('-DOASIS_PACK138_WINDOW','-fno-ipa-icf')
    cpu,entry=compile_probe(ROWS,flags=flags+((FLAG,) if aligned else ()))
    for p in (MSG,OUTPUT-128,*(b-128 for b in BASES)):
        cpu.mem_map(p,4096)

    def invoke():
        cpu.reg_write(UC_ARM_REG_LR,END)
        cpu.reg_write(UC_ARM_REG_SP,0x2e000)
        cpu.emu_start(entry,END,count=500000)
        assert cpu.reg_read(UC_ARM_REG_PC)==END

    invoke()
    readers=unpack('<II',cpu.mem_read(MSG,8))
    assert bool(readers[1])==aligned and readers[0]!=readers[1]
    if window:
        unaligned,=unpack('<I',cpu.mem_read(MSG+32,4))
        assert unaligned not in readers and 0x10000<=unaligned<END
        def count_window(c,pc,size,_):
            addr=c.reg_read(UC_ARM_REG_R0)
            assert addr%8
            seen.append((addr,8))
        cpu.hook_add(UC_HOOK_CODE,count_window,begin=unaligned,end=unaligned)
    def count(c,pc,size,width):
        addr=c.reg_read(UC_ARM_REG_R0)
        if not crop%8 or width==8:
            assert addr%width==0,(crop,pc,addr,width)
        seen.append((addr,width))

    for pc,width in zip(readers,[4,8],strict=True):
        if pc:
            assert 0x10000<=pc<END
            cpu.hook_add(UC_HOOK_CODE,count,width,begin=pc,end=pc)
    random=Random(100)
    guard=b'\x93'*128
    results=[]
    for dy,du,dv,dp in product((0,4),repeat=4):
        pitch=800+((crop+7)//8)*8+dp
        y,u,v=ptrs=[p+d for p,d in zip(BASES,(dy+crop,du+crop//2,dv+crop//2),strict=True)]
        luma,cb,cr=[random.randbytes(n) for n in (800+pitch,400,400)]
        for addr,data in zip(ptrs,(luma,cb,cr),strict=True):
            cpu.mem_write(addr,data)
        cpu.mem_write(MSG+8,pack('<6I',y,u,v,OUTPUT,pitch,crop%8))
        cpu.mem_write(OUTPUT-128,guard+bytes(3200)+guard)
        seen=[]
        invoke()
        expected=bytearray(3200)
        expected[::4]=cb*2
        expected[2::4]=cr*2
        expected[1::2]=luma[:800]+luma[pitch:]
        assert cpu.mem_read(OUTPUT-128,3456)==guard+expected+guard
        width=8 if aligned and all(k%8==0 for k in (y,y+pitch,u,v)) else 4
        yy=8 if group_luma and not ((y|pitch)&7) else width
        if group_chroma and not ((u|v)&7):
            width=8
        if window:width=yy=8
        # Every active byte exactly once. Include neither padding nor a neighbour.
        assert sorted(seen)==sorted((base+i,w) for base,n,w in
            ((y,800,yy),(y+pitch,800,yy),(u,400,width),(v,400,width)) for i in range(0,n,w))
        results.append(len(seen))
    return results


def wide(source,*,flags):
    return compile_probe(source,flags=(*flags,FLAG))


def run(producer=wide):
    if not __debug__:
        raise ValueError('producer checks required')
    base,now=trace(False),trace(True)
    assert base==[600]*16 and now==[300]+base[1:]
    previous=json.loads((Path(__file__).resolve().parents[1]/
        'docs/research/gd13my-hardware-acceleration/oasis91/dsp99-retire.json').read_bytes())
    with ExitStack() as stack:
        for module in (suite.check96_dsp,suite.check96_dsp_pitch,suite.check96_dsp_cancel,
                       suite.check97_dsp_window):
            stack.enter_context(patch.object(module,'compile_probe',producer))
        report=json.loads(json.dumps(suite.run()))
    assert dict(previous,source=report['source'])==report
    return dict(physical=False,compiler='GNU ARM reference semantics',source=report['source'],
                source_loads_per_aligned_row_pair=[base[0],now[0]],
                projected_requests_240_aligned_pairs=[240*base[0],240*now[0]],
                bytes_per_pair=2400,fallback_parity=len(now)-1,
                legacy=report['legacy'],preemptible=report['cases'],
                retired_bytes_at_first_store=report['first_write_bytes'])


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
