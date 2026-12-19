/* OASIS serialized VIDEO handoff for a single globally owned pool.
 * The platform must supply real retirement records under the pool lock.
 * Neither a VID reply nor a mailbox word provides such a record on .061.
 * No default provider and no IOCTL or display access in this layer. */
#ifndef OASIS_DEVICE_POOL_H
#define OASIS_DEVICE_POOL_H
#include "experiments/ce_dsp_lease.h"
#include "ce_aa_ddraw.h"
#include "ce_dsp_vm.h"
#include "ce_vid061.h"

typedef struct {
    I30Lease lease;
    uint32_t owner_epoch, frame, writer, scan, released, copied, reply;
    uint64_t submission, retired_write, display_id;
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
    p->writer=p->scan=p->copied=p->reply=0;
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
    OASISCache clean,OASISCache prepare_output,uint64_t submission,OASISVid061 *request)
{
    I30Lease *l=&p->lease;
    if (!request || !pool_matches(p,f) || l->state!=I30_BOUND || l->blockers ||
        l->revoked || l->bytes>300u*1024u) return 0;
    /* A driver-issued, never-recycled work ID under the pool lock.
     * A caller-local counter or the VID slot is not a submission ID. */
    if (!submission || submission<=p->submission) return pool_fail(p);
    p->submission=submission;
    if (!lease_mapping(l,in,out,l->bytes,shift) || !clean || !prepare_output ||
        clean(l->src_va,l->src_span)!=1 || prepare_output(l->dst_va,l->dst_span)!=1)
        return pool_fail(p);
    /* Caller supplies distinct private storage under the same lock.
     * Never forward a previous in-place response or populate its PA fields.
     * Only the verified 800x480 UYVY, no CSC adjustment profile. */
    *request=(OASISVid061){.codec=6,.status=UINT32_MAX,.width=800,.height=480,
        .surface_width=800,.surface_height=480,.pitch=1600,
        .input_va=l->src_va,.input_size=l->bytes,.output_va=l->dst_va,.slot=f->key.slot};
    request->reserved34[1]=request->reserved34[2]=UINT32_MAX;
    return lease_submit(l,f->key,in,out,l->bytes,shift);
}

/* Consume the synchronous metadata before accepting a separately sourced
 * retirement. VID success alone cannot move the lease out of I30_DMA. */
static inline int pool_vid_reply(OASISPool *p,const OASISFrame *f,uint64_t work,
    const OASISVid061 *r,int accepted,uint32_t status)
{
    I30Lease *l=&p->lease;
    if (!pool_matches(p,f) || l->state!=I30_DMA || p->reply || work!=p->submission)
        return 0;
    if (!r || accepted!=1 || status || r->status || r->slot!=f->key.slot ||
        r->other_slot || r->codec!=6 || r->width!=800 || r->height!=480 ||
        r->surface_width!=800 || r->surface_height!=480 || r->pitch!=1600 ||
        r->csc[0] || r->csc[1] || r->csc[2] || r->input_va!=l->src_va ||
        r->output_va!=l->dst_va || r->input_pa!=l->src || r->output_pa!=l->dst ||
        r->input_size!=l->bytes || r->reserved34[1]!=l->bytes || r->reserved34[2]>1)
        return pool_fail(p);
    p->reply=1;
    return 1;
}

/* Internal normalized completion, not the VID or TI wire layout.
 * The platform must sample all writers after the last descriptor and
 * correlate the allocation release with the displayed picture. Per-channel
 * status bits can repeat within one AU and must not populate this record. */
typedef struct {
    OASISFrame identity;
    uint64_t work_id, last_write, visible_through, released_through;
    uint32_t consumed, produced, pending, retained, error;
} OASISCompletion;

/* A generation-qualified hardware writer retirement is a prerequisite.
 * Retire a revoked frame without presenting it, even if the camera left. */
static inline int pool_retired_writer(OASISPool *p,const OASISFrame *f,
    const I30DspPages *in,const I30DspPages *out,unsigned shift,OASISCache invalidate,
    const OASISCompletion *done)
{
    I30Lease *l=&p->lease;
    if (!pool_matches(p,f) || l->state!=I30_DMA || p->writer) return 0;
    /* Old interrupts never retire a newer frame. Pending work may report
     * again, but timeouts or contradictory terminal records quarantine it. */
    if (!done || done->work_id!=p->submission || !pool_matches(p,&done->identity))
        return 0;
    if (done->error) return pool_fail(p);
    if (!p->reply || done->pending || done->retained) return 0;
    /* The provider must extend the fence monotonically across the pool
     * lifetime. Never accept a recycled write watermark on a new work ID. */
    if (done->last_write<=p->retired_write || done->visible_through!=done->last_write ||
        done->released_through!=done->last_write || done->consumed!=l->bytes ||
        done->produced!=800u*480u*2u) return pool_fail(p);
    __asm__ volatile("dsb sy" ::: "memory");
    if (!lease_mapping(l,in,out,l->bytes,shift) || !invalidate ||
        invalidate(l->dst_va,l->dst_span)!=1 || !lease_complete(l,f->key,in,out,shift))
        return pool_fail(p);
    p->retired_write=done->last_write;
    p->writer=1;
    return 1;
}

/* A VID writer fence does not retire the LCD reader. A hardware display
 * provider must reserve a monotonically extending presentation ID and
 * retire it only after both DSS banks and all outstanding reads are clear.
 * Neither a register flip nor a single vsync proves this. */
typedef struct {
    OASISFrame identity;
    uint64_t work_id, display_id, retired_id;
    uint32_t active_banks, pending_reads, error;
} OASISScanEnd;

static inline int pool_begin_scan(OASISPool *p,const OASISFrame *f,
    const I30DspPages *in,const I30DspPages *out,unsigned shift,uint64_t display_id)
{
    if (!pool_matches(p,f) || !p->writer || p->scan || display_id<=p->display_id ||
        !lease_event(&p->lease,f->key,I30_SHOW,in,out,shift)) return 0;
    p->display_id=display_id;
    p->scan=1;
    return 1;
}

static inline int pool_end_scan(OASISPool *p,const OASISScanEnd *end,
    const I30DspPages *in,const I30DspPages *out,unsigned shift)
{
    if (!p->scan || !end || !pool_matches(p,&end->identity) ||
        end->work_id!=p->submission || end->display_id!=p->display_id) return 0;
    if (end->error) return pool_fail(p);
    if (end->active_banks || end->pending_reads || end->retired_id!=p->display_id) return 0;
    if (!lease_event(&p->lease,end->identity.key,I30_SCAN_ENDED,in,out,shift)) return 0;
    p->scan=0;
    return 1;
}

/* Alternative to direct DSS scanout. Copy exactly once into a private
 * CPU allocation in the existing WM_COPYDATA format, never export a DMA
 * address. Caller guarantees no physical alias to VIDEO, stable page locks
 * and a separate live display grant until delivery. Poll the revocation
 * latch between rows. Never call SendMessage under the pool lock. */
typedef struct {
    I30VideoGeometry shape;
    uint32_t pixels[800*480/2];
} OASISPacket;
typedef int (*OASISGranted)(const OASISFrame *);
static inline int pool_snapshot(OASISPool *p,const OASISFrame *f,
    const I30DspPages *in,const I30DspPages *out,unsigned shift,
    OASISPacket *private_packet,size_t capacity,OASISGranted granted,I30DdrawCopy *copy)
{
    I30Lease *l=&p->lease;
    if (!copy) return 0;
    *copy=(I30DdrawCopy){0};
    if (!pool_matches(p,f) || !p->writer || l->state!=I30_READY ||
        l->revoked || l->blockers || !lease_mapping(l,in,out,l->bytes,shift))
        return 0;
    /* One attempt per retired writer. Never retry an abandoned snapshot. */
    l->state=I30_RETIRE;
    const uintptr_t start=(uintptr_t)private_packet;
    if (!granted || !start || (start&3U) || capacity<sizeof(*private_packet) ||
        start>UINTPTR_MAX-sizeof(*private_packet)) return 0;
    const uintptr_t end=start+sizeof(*private_packet);
    if ((start<l->dst_va+l->dst_span && end>l->dst_va) ||
        (start<l->src_va+l->src_span && end>l->src_va)) return 0;
    const volatile uint32_t *pixels=(const volatile uint32_t *)(uintptr_t)l->dst_va;
    for (unsigned y=0;y<480;y++){
        if (granted(f)!=1) return 0;
        for (unsigned x=y*400;x<(y+1)*400;x++)
            private_packet->pixels[x]=pixels[x];
    }
    __asm__ volatile("dsb sy" ::: "memory");
    if (granted(f)!=1 || l->revoked || l->blockers ||
        !lease_mapping(l,in,out,l->bytes,shift)) return 0;
    private_packet->shape=(I30VideoGeometry){800,480,0,0,800,480};
    *copy=(I30DdrawCopy){I30_DDRAW_UYVY_TAG,sizeof(*private_packet),private_packet};
    p->copied=1;
    return 1;
}

/* Stay within one exclusive VID allocation. No FREE or re-ALLOC per AU.
 * Only the detached UYVY path qualifies: no DSS read of the source pool.
 * Caller holds the platform lock, retains both page locks and owns a
 * non-aliasing private display packet. Never infer ownership from a timeout.
 * Frame and lease generation both advance, including for same-length AUs. */
static inline int pool_next_au(OASISPool *p,const OASISFrame *previous,
    const I30DspPages *in,const I30DspPages *out,unsigned shift,
    uint32_t bytes,OASISGranted granted,OASISFrame *next)
{
    I30Lease *l=&p->lease;
    if (!next || !pool_matches(p,previous) || l->state!=I30_RETIRE ||
        !p->copied || !p->writer || p->scan || p->released || !p->retired_write ||
        !bytes || bytes>l->src_span || p->frame==UINT32_MAX ||
        l->key.generation==UINT32_MAX || l->revoked || l->blockers) return 0;
    if (!granted || granted(previous)!=1) {
        l->revoked=1;
        return 0;
    }
    if (l->revoked || l->blockers || l->state!=I30_RETIRE ||
        !lease_mapping(l,in,out,l->bytes,shift)) return 0;
    __asm__ volatile("dsb sy" ::: "memory");
    ++l->key.generation;
    ++p->frame;
    l->bytes=bytes;
    l->state=I30_BOUND;
    p->copied=p->writer=p->reply=0;
    *next=(OASISFrame){l->key,p->owner_epoch,p->frame,l->src,l->dst};
    return 1;
}

typedef int (*OASISRelease)(const OASISFrame *,uint32_t va,uint32_t pa,uint32_t span);
static inline int pool_release(OASISPool *p,const OASISFrame *f,
    const I30DspPages *in,const I30DspPages *out,unsigned shift,OASISRelease unmap,OASISQuery query)
{
    I30Lease *l=&p->lease;
    if (!pool_matches(p,f) || p->scan || p->released || !unmap ||
        !lease_event(l,f->key,I30_START_RELEASE,in,out,shift)) return 0;
    /* Both page locks are still held here. The provider releases the
     * matching lock and issues exactly one FREE under the pool mutex. */
    if (!oasis_vm_range(query,l->src_va,l->src_span,OASIS_COMMITTED) ||
        !oasis_vm_range(query,l->dst_va,l->dst_span,OASIS_COMMITTED) ||
        unmap(f,l->dst_va,l->dst,l->dst_span)!=1 ||
        !oasis_vm_range(query,l->dst_va,l->dst_span,OASIS_FREE)) return pool_fail(p);
    p->released=2;
    /* The output mapping is gone. Never dereference its PFN array again. */
    if (!i30_dsp_pages_valid(in,l->bytes,shift) || in->va!=l->src_va ||
        in->pa!=l->src || in->capacity!=l->src_span ||
        !oasis_vm_range(query,l->src_va,l->src_span,OASIS_COMMITTED) ||
        unmap(f,l->src_va,l->src,l->src_span)!=1 ||
        !oasis_vm_range(query,l->src_va,l->src_span,OASIS_FREE) ||
        !oasis_vm_range(query,l->dst_va,l->dst_span,OASIS_FREE)) return pool_fail(p);
    p->released=3;
    return lease_event(l,f->key,I30_UNMAPPED,0,0,shift);
}
#ifdef OASIS_CE061_VM
/* Same-process CE only. The release provider must check ownership, unlock
 * and return each mapping once. No VID handles are opened by this code. */
static inline int pool_release_ce061(OASISPool *p,const OASISFrame *f,
    const I30DspPages *in,const I30DspPages *out,unsigned shift,OASISRelease unmap)
{
    return pool_release(p,f,in,out,shift,unmap,VirtualQuery);
}
#endif
#endif
