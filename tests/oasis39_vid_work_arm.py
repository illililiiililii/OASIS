"""OASIS CE worker + stock .061 ARM decode marshalling. Stop BEFORE DSP I/O.
Synthetic VM/slot only. No DSP status, cache completion or display returned.
"""
from pathlib import Path
from struct import pack, unpack
from unicorn import Uc, UC_MODE_ARM, UC_ARCH_ARM, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0 as R0, UC_ARM_REG_PC as PC, UC_ARM_REG_SP as SP, UC_ARM_REG_LR as LR
import pefile

import oasis37_return_arm as arm
from oasis_dmb24 import checked, VID

SRC, DST = 0x31000000, 0x32000000
SPA, DPA = 0x83600000, 0x8364b000
BASE, REQ, SLOT = 0x10000000, 0x210000, 0x212000
CALL = arm.C.split("int probe(")[0]+"""
#include "../ce_vid_work.h"
static int held;
static int cache_model(uint32_t va,uint32_t span) {return held==1;}
static void enter(void *p) {++held;}
static void leave(void *p) {--held;}
int probe(I30DspPages *in,I30DspPages *out,unsigned cancel) {
    OASISPool p={0};
    OASISFrame f;
    OASISVidWorker w={enter,leave,&p,cache_model,cache_model};
    if(!pool_claim(&p,1,0x44332211,1) ||
       !pool_bind(&p,p.lease.key,in,1516,out,8,&f)) return 99;
    if(cancel) lease_block(&p.lease,I30_REAR,1);
    int code=oasis_vid061_decode(&w,&p,f,in,out,8,0x100000001ull);
    if(held || !in->locked || !out->locked || p.writer || p.reply || p.released) return 98;
    if(cancel) return !code && p.lease.state==I30_RETIRE ? 1:97;
    if(code!=OASIS_VID_FAULT || p.lease.state!=I30_QUARANTINE) return 96;
    return oasis_vid061_decode(&w,&p,f,in,out,8,0x100000002ull)==OASIS_VID_FAULT ? 2:95;
}
"""

def stock(image, request, fail):
    # Start inside the stock dispatcher at the .061 slot lookup with
    # a fixture slot pointing to its original method. No fake INIT reply.
    u=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    u.mem_map(BASE,(len(image)+4095)&~4095)
    u.mem_write(BASE,image)
    u.mem_map(REQ,0x10000)
    u.mem_map(0xffff0000,65536)
    def put(addr,*values):
        u.mem_write(addr,pack('<%dI'%len(values),*values))
    u.mem_write(REQ,request)
    put(REQ+0x404,REQ+0x800)
    put(REQ+0x84c,SLOT)
    put(SLOT,SLOT+0x400)
    put(SLOT+0x404,BASE+0x9af8)
    put(0xffffcb04,4096,8)
    seen=[]
    def pin(c,addr,size,user):
        a,b,d,n=[c.reg_read(R0+i) for i in range(4)]
        assert b==4096 and n==2 and a in (DST,SRC)
        seen.append(a)
        if fail!=a:
            put(d,(DPA if a==DST else SPA)>>8)
        c.reg_write(R0,int(fail!=a))
        c.reg_write(PC,c.reg_read(LR))
    u.hook_add(UC_HOOK_CODE,pin,begin=BASE+0xe164,end=BASE+0xe164)
    u.reg_write(SP,REQ+0xf000)
    u.reg_write(R0,REQ)
    u.reg_write(R0+1,REQ+0x400)
    u.emu_start(BASE+0xb1c0,BASE+0xb264,count=2000)
    assert u.reg_read(PC)==BASE+0xb264 and seen==[DST,SRC]
    fields=unpack('<16I',u.mem_read(SLOT+0xf8,64))
    assert (fields[1],fields[3],fields[4],fields[11])==(
        0 if fail==DST else DPA,0 if fail==SRC else SPA,1516,1600),fields
    print('pre-bridge',hex(fail),[hex(fields[k]) for k in (1,3,4,11)])

def main():
    if not __debug__:
        raise RuntimeError("assertions required")
    raw=checked(Path('D:/gd13my-h264-neon/build/ti-codec-static/rom/videodev.dll'),VID)
    image=pefile.PE(data=raw).get_memory_mapped_image()
    c,pc=arm.compile_probe(CALL,flags=(f'-Wl,--defsym,DeviceIoControl={arm.IOCTL}',))
    for i,(va,pa,n) in enumerate(((SRC,SPA,75),(DST,DPA,188))):
        ptr=0x24000+1024*i
        c.mem_write(ptr,pack('<%dI'%n,*[(pa+4096*j)>>8 for j in range(n)]))
        c.mem_write(0x23000+24*i,pack('<6I',va,pa,4096*n,n,ptr,1))
    calls=[]
    def api(cpu,addr,size,user):
        a,b,d,n=[cpu.reg_read(R0+i) for i in range(4)]
        assert (a,b,n)==(0x44332211,0x22080c,556)
        p,count,x,y=unpack('<4I',cpu.mem_read(cpu.reg_read(SP),16))
        assert (count,x,y)==(4,0,0) and cpu.mem_read(p,4)==b'\xff'*4
        data=bytes(cpu.mem_read(d,n))
        assert unpack('<5I',data[32:52])==(SRC,0,1516,DST,0)
        for fail in (0,SRC,DST):
            stock(image,data,fail)
        calls.append(b)
        cpu.reg_write(R0,0)  # transport failure
        cpu.reg_write(PC,cpu.reg_read(LR))
    c.hook_add(UC_HOOK_CODE,api,begin=arm.IOCTL,end=arm.IOCTL)
    for cancel in (1,0):
        c.reg_write(R0,0x23000)
        c.reg_write(R0+1,0x23018)
        c.reg_write(R0+2,cancel)
        c.reg_write(SP,0x2fff0)
        c.reg_write(LR,0x2fff8)
        c.emu_start(pc,0x2fff8,count=150000)
        assert c.reg_read(PC)==0x2fff8 and c.reg_read(R0)==2-cancel,(c.reg_read(R0),calls)
        assert len(calls)==1-cancel
    print('rear before publication: unsent; ambiguous transport: no retry or release')

if __name__=='__main__':
    main()
