/* OASIS serialized VIDEO handoff for a single globally owned pool.
 * The platform must supply real retirement records under the pool lock.
 * Neither a VID reply nor a mailbox word provides such a record on .061.
 * No default provider and no IOCTL or display access in this layer. */
#ifndef OASIS_DEVICE_POOL_H
#define OASIS_DEVICE_POOL_H
#include "experiments/ce_dsp_lease.h"

typedef struct {
    I30Lease lease;
    uint32_t owner_epoch, frame, writer, scan, released;
} OASISPool;

typedef struct {
    I30LeaseKey key;
    uint32_t epoch, frame, source, dest;
} OASISFrame;

static inline int pool_matches(const OASISPool *p, const OASISFrame *f)
{
    return f && lease_matches(&p->lease,f->key) && f->epoch &&
        f->epoch==p->owner_epoch && f->frame && f->frame==p->frame &&
        f->source==p->lease.src && f->dest==p->lease.dst;
}

static inline int pool_fail(OASISPool *p)
{
    lease_fault(&p->lease);
    return 0;
}

/* Called only after a platform-wide claim, before allocating either page set.
 * The epoch must be monotonic across DMB and AA, not a per-process counter. */
static inline int pool_claim(OASISPool *p,uint32_t epoch,uint32_t handle,uint32_t slot)
{
    if (!epoch || epoch<=p->owner_epoch || p->frame==UINT32_MAX ||
        !lease_reserve(&p->lease,handle,slot)) return 0;
    p->owner_epoch=epoch;
    ++p->frame;
    p->released=0;
    p->writer=p->scan=0;
    return 1;
}

/* The allocator must confirm both spans. An ambiguous partial allocation
 * poisons the pool. No free against an untrusted handle or a reply VA. */
static inline int pool_bind(OASISPool *p, I30LeaseKey key,
                            const I30DspPages *in, uint32_t bytes,
                            const I30DspPages *out, unsigned shift, OASISFrame *f)
{
    if (!lease_matches(&p->lease,key) || p->lease.state!=I30_ALLOCATING) return 0;
    if (!f || !lease_bind(&p->lease,key,in,bytes,out,shift)) return pool_fail(p);
    *f=(OASISFrame){key,p->owner_epoch,p->frame,in->pa,out->pa};
    return 1;
}

/* Serialized BSP operations return exactly 1 after the whole locked range
 * has been maintained. The barrier alone cannot perform cache maintenance. */
typedef int (*OASISCache)(uint32_t va,uint32_t length);
static inline int pool_publish(OASISPool *p,const OASISFrame *f,
    const I30DspPages *in,const I30DspPages *out,unsigned shift,
    OASISCache clean,OASISCache prepare_output)
{
    I30Lease *l=&p->lease;
    if (!pool_matches(p,f) || l->state!=I30_BOUND || l->blockers) return 0;
    if (!lease_mapping(l,in,out,l->bytes,shift) || !clean || !prepare_output ||
        clean(l->src_va,l->src_span)!=1 || prepare_output(l->dst_va,l->dst_span)!=1)
        return pool_fail(p);
    return lease_submit(l,f->key,in,out,l->bytes,shift);
}

/* A generation-qualified hardware writer retirement is a prerequisite.
 * Retire a revoked frame without presenting it, even if the camera left. */
static inline int pool_retired_writer(OASISPool *p,const OASISFrame *f,
    const I30DspPages *in,const I30DspPages *out,unsigned shift,OASISCache invalidate)
{
    I30Lease *l=&p->lease;
    if (!pool_matches(p,f) || l->state!=I30_DMA || p->writer) return 0;
    __asm__ volatile("dsb sy" ::: "memory");
    if (!lease_mapping(l,in,out,l->bytes,shift) || !invalidate ||
        invalidate(l->dst_va,l->dst_span)!=1 || !lease_complete(l,f->key,in,out,shift))
        return pool_fail(p);
    p->writer=1;
    return 1;
}

static inline int pool_display(OASISPool *p,const OASISFrame *f,enum I30LeaseEvent event,
    const I30DspPages *in,const I30DspPages *out,unsigned shift)
{
    if (!pool_matches(p,f) || !p->writer || (event!=I30_SHOW && event!=I30_SCAN_ENDED))
        return 0;
    if (!lease_event(&p->lease,f->key,event,in,out,shift)) return 0;
    p->scan=event==I30_SHOW;
    return 1;
}

typedef int (*OASISRelease)(const OASISFrame *,uint32_t va,uint32_t pa,uint32_t span);
static inline int pool_release(OASISPool *p,const OASISFrame *f,
    const I30DspPages *in,const I30DspPages *out,unsigned shift,OASISRelease unmap)
{
    I30Lease *l=&p->lease;
    if (!pool_matches(p,f) || p->scan || p->released || !unmap ||
        !lease_event(l,f->key,I30_START_RELEASE,in,out,shift)) return 0;
    if (unmap(f,l->dst_va,l->dst,l->dst_span)!=1) return pool_fail(p);
    p->released=2;
    /* The output mapping is gone. Never dereference its PFN array again. */
    if (!i30_dsp_pages_valid(in,l->bytes,shift) || in->va!=l->src_va ||
        in->pa!=l->src || in->capacity!=l->src_span ||
        unmap(f,l->src_va,l->src,l->src_span)!=1) return pool_fail(p);
    p->released=3;
    return lease_event(l,f->key,I30_UNMAPPED,0,0,shift);
}
#endif
