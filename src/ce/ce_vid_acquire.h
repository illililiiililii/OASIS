/* OASIS .061 exclusive VIDEO pool, same owning process as ce_vid_return.h.
 * An external platform owner must exclude stock DMB and every other user.
 * No device open, INIT, submission, display or physical-address access. */
#ifndef OASIS_CE_VID_ACQUIRE_H
#define OASIS_CE_VID_ACQUIRE_H
#include "ce_vid_return.h"

/* Supply the target SDK's write-lock flag. Never infer it from the stock
 * single-page translation call (which does not check LockPages success). */
#ifndef LOCKFLAG_WRITE
#error Supply LOCKFLAG_WRITE from the CE SDK before building the lock adapter
#endif
extern int LockPages(void *,uint32_t,uint32_t *,int); /* .061 COREDLL 1161 */

enum { OASIS_AU_PAGES=75, OASIS_UYVY_PAGES=188 };
typedef struct {
    I30DspPages in,out;
    uint32_t src[OASIS_AU_PAGES],dst[OASIS_UYVY_PAGES];
} OASISVidBacking;

static inline int oasis_vid061_reserve(uint32_t handle,I30DspPages *m,unsigned pages)
{
    uint32_t span=pages*4096u, req[3]={0,0,span}, unused=UINT32_MAX;
    if (!DeviceIoControl((CE_HANDLE)(uintptr_t)handle,0x220800,
                         req,sizeof(req),&unused,sizeof(unused),0,0)) return 0;
    *m=(I30DspPages){req[0],req[1],span,pages,0,0};
    return req[2]==span && m->pa>=0x83600000u && m->pa<=0x83c00000u-span &&
        !(m->pa&4095u) && oasis_vm_range(VirtualQuery,m->va,span,OASIS_COMMITTED);
}

static inline int oasis_vid061_pin(I30DspPages *m,uint32_t *vector,unsigned shift)
{
    /* Even an API which leaves the last PFN untouched must fail. */
    for (unsigned i=0;i<m->count;i++) vector[i]=0;
    if (!LockPages((void *)(uintptr_t)m->va,m->capacity,vector,LOCKFLAG_WRITE))
        return 0;
    m->locked=1;
    m->pfns=vector;
    return i30_dsp_pages_valid(m,m->capacity,shift);
}

/* Caller supplies fresh private zeroed backing, stable through retirement.
 * A failed mapping may already have changed the allocator. In that case
 * unwind only successful local pins and retain the allocation for isolation.
 * No blind VID_FREE and no retry on the partially modified stock list. */
static inline int pool_acquire_vid061(OASISPool *p,I30LeaseKey key,
    OASISVidBacking *b,uint32_t bytes,unsigned page_size,unsigned shift,OASISFrame *frame)
{
    if (!p || !b || !frame || !lease_matches(&p->lease,key) ||
        p->lease.state!=I30_ALLOCATING) return 0;
    if (!bytes || bytes>OASIS_AU_PAGES*4096u || page_size!=4096 || shift>12 ||
        b->in.va || b->out.va || b->in.locked || b->out.locked ||
        p->lease.revoked || p->lease.blockers) return 0;
    I30DspPages *in=&b->in,*out=&b->out;
    if (!oasis_vid061_reserve(key.handle,in,OASIS_AU_PAGES) ||
        !oasis_vid061_reserve(key.handle,out,OASIS_UYVY_PAGES) ||
        (in->va<out->va+out->capacity && out->va<in->va+in->capacity) ||
        (in->pa<out->pa+out->capacity && out->pa<in->pa+in->capacity))
        return pool_fail(p);
    if (oasis_vid061_pin(in,b->src,shift) && oasis_vid061_pin(out,b->dst,shift) &&
        oasis_vm_range(VirtualQuery,in->va,in->capacity,OASIS_COMMITTED) &&
        oasis_vm_range(VirtualQuery,out->va,out->capacity,OASIS_COMMITTED) &&
        pool_bind(p,key,in,bytes,out,shift,frame)) return 1;
    I30DspPages *pins[2]={out,in};
    for (unsigned i=0;i<2;i++) {
        I30DspPages *m=pins[i];
        if (m->locked && UnlockPages((void *)(uintptr_t)m->va,m->capacity)) {
            m->locked=0;
            m->pfns=0;
        }
    }
    return pool_fail(p);
}
#endif
