/* Serialized ARM policy, one authority per VIDEO pool. No IOCTL or observer.
 * Caller must serialize events AND associated operations, keep this object
 * alive across reopen, and obtain system-wide exclusion before reservation.
 * The stock dispatcher cannot currently meet those preconditions. */
#ifndef I30_DSP_LEASE_H
#define I30_DSP_LEASE_H
#include "ce_dsp_pages.h"

typedef struct {
    uint32_t handle, slot, generation;
} I30LeaseKey;

enum I30LeaseState {
    I30_FREE, I30_ALLOCATING, I30_BOUND, I30_DMA, I30_READY,
    I30_SCAN, I30_RETIRE, I30_RELEASING, I30_QUARANTINE
};
enum { I30_REAR = 1, I30_DMB = 2 };
typedef struct {
    I30LeaseKey key;
    uint32_t src, dst, bytes, blockers;
    uint32_t src_va, dst_va, src_span, dst_span;
    unsigned pfn_shift;
    enum I30LeaseState state;
    unsigned revoked;
} I30Lease;

static inline int lease_matches(const I30Lease *l, I30LeaseKey k)
{
    return k.generation && k.generation == l->key.generation &&
           k.slot == l->key.slot && k.handle == l->key.handle;
}

static inline int lease_reserve(I30Lease *l, uint32_t handle, uint32_t slot)
{
    if (!handle || handle == UINT32_MAX || !slot || slot > 16 ||
        l->state != I30_FREE || l->blockers || l->key.generation == UINT32_MAX)
        return 0;
    l->key = (I30LeaseKey){handle, slot, l->key.generation + 1};
    l->revoked = 0;
    l->state = I30_ALLOCATING;
    return 1;
}

/* Ambiguous failure, including partial allocation/free or timeout.
 * No automatic retry, FREE, CLEAN or slot reuse. */
static inline void lease_fault(I30Lease *l)
{
    if (l->state != I30_FREE) {
        l->revoked = 1;
        l->state = I30_QUARANTINE;
    }
}

static inline void lease_block(I30Lease *l, unsigned reason, int active)
{
    if (!active) {
        l->blockers &= ~reason;
        return;
    }
    l->blockers |= reason;
    l->revoked = 1;
    if (l->state == I30_BOUND || l->state == I30_READY)
        l->state = I30_RETIRE;
    /* DMA, scanout and allocator operations still own their buffers. */
}

static inline int lease_bind(I30Lease *l, I30LeaseKey k,
                             const I30DspPages *in, uint32_t bytes,
                             const I30DspPages *out, unsigned shift)
{
    if (!lease_matches(l,k) || l->state != I30_ALLOCATING)
        return 0;
    if (!i30_dsp_video_pair(in, bytes, out, shift)) {
        lease_fault(l);
        return 0;
    }
    l->src = in->pa;
    l->dst = out->pa;
    l->bytes = bytes;
    l->src_va = in->va;
    l->dst_va = out->va;
    l->src_span = in->capacity;
    l->dst_span = out->capacity;
    l->pfn_shift = shift;
    l->state = l->revoked ? I30_RETIRE : I30_BOUND;
    return 1;
}

static inline int lease_mapping(I30Lease *l, const I30DspPages *in,
                                const I30DspPages *out, uint32_t bytes, unsigned shift)
{
    if (bytes != l->bytes || shift != l->pfn_shift ||
        !i30_dsp_video_pair(in, bytes, out, shift) ||
        in->pa != l->src || out->pa != l->dst ||
        in->va != l->src_va || out->va != l->dst_va ||
        in->capacity != l->src_span || out->capacity != l->dst_span) {
        lease_fault(l);
        return 0;
    }
    return 1;
}

/* Only at final transport after independent mapping/cache maintenance.
 * DSB orders completed maintenance; it cannot clean lines or wait for DMA. */
static inline int lease_submit(I30Lease *l, I30LeaseKey k,
                               const I30DspPages *in, const I30DspPages *out,
                               uint32_t bytes, unsigned shift)
{
    if (!lease_matches(l,k) || l->state != I30_BOUND || l->revoked)
        return 0;
    /* Supply current locked mappings, not just the first PA of each buffer.
     * The transport must use the checked lease addresses under the same lock. */
    if (!lease_mapping(l,in,out,bytes,shift))
        return 0;
    l->state = I30_DMA;
    __asm__ volatile("dsb sy" ::: "memory");
    return 1;
}

/* Only after confirmed writer retirement and cache synchronization.
 * Reacquire the page evidence under the original locks before publishing
 * or retiring. Revocation does not authorize an unverified release. */
static inline int lease_complete(I30Lease *l, I30LeaseKey k,
                                 const I30DspPages *in, const I30DspPages *out,
                                 unsigned shift)
{
    if (!lease_matches(l,k) || l->state != I30_DMA ||
        !lease_mapping(l,in,out,l->bytes,shift))
        return 0;
    __asm__ volatile("dsb sy" ::: "memory");
    l->state = l->revoked ? I30_RETIRE : I30_READY;
    return 1;
}

enum I30LeaseEvent {
    I30_SHOW = 1, I30_SCAN_ENDED,
    I30_START_RELEASE, I30_UNMAPPED
};

/* External facts required: DMA_QUIESCENT after all writers and cache sync,
 * SCAN_ENDED after last DSS fetch, UNMAPPED after both releases verified.
 * Never derive these events from VID BOOL, mailbox ACK or a timer. */
/* Remap or loss of either lock after decode must also stop DSS publication
 * and allocator hand-back. UNMAPPED is post-release, never dereference old PFNs. */
static inline int lease_event(I30Lease *l, I30LeaseKey k, enum I30LeaseEvent e,
                              const I30DspPages *in, const I30DspPages *out, unsigned shift)
{
    if (!lease_matches(l,k))
        return 0;
    switch (e) {
    case I30_SHOW:
        if (l->state != I30_READY || l->revoked) return 0;
        if (!lease_mapping(l,in,out,l->bytes,shift)) return 0;
        __asm__ volatile("dsb sy" ::: "memory");
        l->state = I30_SCAN;
        return 1;
    case I30_SCAN_ENDED:
        if (l->state != I30_SCAN) return 0;
        if (!lease_mapping(l,in,out,l->bytes,shift)) return 0;
        __asm__ volatile("dsb sy" ::: "memory");
        l->state = I30_RETIRE;
        return 1;
    case I30_START_RELEASE:
        if (l->state != I30_RETIRE) return 0;
        if (!lease_mapping(l,in,out,l->bytes,shift)) return 0;
        __asm__ volatile("dsb sy" ::: "memory");
        l->state = I30_RELEASING;
        return 1;
    case I30_UNMAPPED:
        if (l->state != I30_RELEASING) return 0;
        l->src = l->dst = l->bytes = 0;
        l->src_va = l->dst_va = l->src_span = l->dst_span = 0;
        l->pfn_shift = 0;
        l->state = I30_FREE;
        return 1;
    default:
        return 0;
    }
}
#endif
