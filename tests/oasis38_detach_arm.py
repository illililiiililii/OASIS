"""ARM CE detach. Stock allocator / modeled VM, no producer or completion injection."""
import oasis37_return_arm as arm

CODE=arm.C.split("int probe(")[0]+"""
#include "../ce_vid_detach.h"
static unsigned calls;
static uint64_t current;
static uint64_t live(void *ctx) {return current;}
static int busy(void *ctx,const I30VideoGeometry *g,const uint8_t *pixels) {
    OASISDelivery *d=ctx;
    ++calls;
    if (d->grant || !d->sending || g!=&d->packet.shape ||
        pixels!=(const uint8_t*)d->packet.pixels ||
        oasis_send_detached(d,ctx,live,busy)!=0) return 9;
    if (calls==2) current++;
    return 0; /* display busy, never a completion */
}
static int grant(const OASISFrame *f){return current!=0;}
static int flush(uint32_t va,uint32_t span){return 0;}
int probe(I30DspPages *in,I30DspPages *out,int submission) {
    OASISDelivery *d=(void*)0x40000;
    /* Independently owned CPU packet only. Lose grant, retry, then
       lose it during synchronous IPC. No mapping of VIDEO into the LCD. */
    calls=d->sending=0;
    d->grant=5;
    current=0x100000005ull;
    if (oasis_send_detached(d,d,live,busy)!=-1 || calls || d->grant) return 91;
    d->grant=current;
    if (oasis_send_detached(d,d,live,busy) || calls!=1 || d->grant) return 92;
    if (oasis_send_detached(d,d,live,busy) || calls!=1) return 93;
    d->grant=current;
    if (oasis_send_detached(d,d,live,busy)!=-1 || calls!=2 || d->grant) return 94;

    OASISPool p={0};
    OASISFrame f,next;
    if (!pool_claim(&p,1,0x20000000,1) ||
        !pool_bind(&p,p.lease.key,in,128,out,8,&f)) return 99;
    if (submission && !lease_submit(&p.lease,f.key,in,out,128,8)) return 98;
    lease_block(&p.lease,I30_REAR,1);
    if (pool_detach_vid061(&p,&f,in,out,8,0,flush,grant,d,current,128,&next)!=OASIS_HELD)
        return 95;
    lease_block(&p.lease,I30_REAR,0);
    int result=pool_detach_vid061(&p,&f,in,out,8,0,flush,grant,d,current,0,0);
    if (d->grant || calls!=2) return 96;
    if (submission) return result==OASIS_HELD && p.lease.state==I30_DMA &&
        in->locked && out->locked ? 2:97;
    if (result==OASIS_RETURNED && p.lease.state==I30_FREE && p.released==3) return 1;
    return result==OASIS_ISOLATED && p.lease.state==I30_QUARANTINE ? 0:90;
}
"""

if __name__=='__main__':
    raw=arm.Path('D:/gd13my-h264-neon/build/ti-codec-static/rom/videodev.dll').read_bytes()
    if not __debug__ or arm.hashlib.sha256(raw).hexdigest()!=arm.vid.PIN:
        raise ValueError('require assertions and .061 videodev')
    image=arm.pefile.PE(data=raw,fast_load=True).get_memory_mapped_image()
    cpu,pc=arm.compile_probe(CODE,flags=tuple(f'-Wl,--defsym,{k}={v}' for k,v in (
        ('VirtualQuery',arm.QUERY),('UnlockPages',arm.UNLOCK),('DeviceIoControl',arm.IOCTL))))
    cpu.mem_map(0x40000,0xc0000)
    original=arm.vid.BYTES
    try:
        arm.vid.BYTES=arm.SPAN
        for fault in ('pending','dst','src','clean'):
            arm.run(cpu,pc,image,fault)
    finally:
        arm.vid.BYTES=original
