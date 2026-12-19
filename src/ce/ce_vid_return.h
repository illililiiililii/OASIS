/* OASIS .061 ARM32. Private VIDEO allocation teardown only.
 * No open, no frame submission, no physical access. Not a device enable.
 * Requires the pool owner to exclude every other VIDEO client (including
 * DMB) through verification and indefinitely on quarantine. Stock VID's
 * per-IOCTL critical section alone cannot do that. */
#ifndef OASIS_CE_VID_RETURN_H
#define OASIS_CE_VID_RETURN_H
#ifndef OASIS_CE061_VM
#error Requires CE VirtualQuery in the process owning both mappings
#endif
#include "ce_dsp_pool.h"
#include "ce_minimal.h"

/* .061 COREDLL 1162 and 179. Only undo the caller's independent full
 * span page locks. Never balance the driver's internal PFN queries. */
extern int UnlockPages(void *,uint32_t);
extern int DeviceIoControl(CE_HANDLE,uint32_t,void *,uint32_t,void *,uint32_t,uint32_t *,void *);

static inline int oasis_vid061_drop_locked(const OASISFrame *f,uint32_t va,
                                          uint32_t pa,uint32_t span)
{
    /* .061 a9d4 -> d8e4 searches by VA only. Do not use a driver reply
     * buffer as the free request. Unlock can fail or change VM state. */
    uint32_t request[3]={va,pa,span}, unused=UINT32_MAX;
    if (!UnlockPages((void *)(uintptr_t)va,span) ||
        !oasis_vm_range(VirtualQuery,va,span,OASIS_COMMITTED)) return 0;
    __asm__ volatile("dsb sy" ::: "memory");
    return DeviceIoControl((CE_HANDLE)(uintptr_t)f->key.handle,0x220804,
        request,sizeof(request),&unused,sizeof(unused),0,0)!=0;
}

/* f.key.handle must be the original live VID file handle. Use only
 * dedicated page-aligned VID_ALLOC requests of exactly these spans.
 * Both descriptors and PFN vectors must live outside the VIDEO mappings.
 * A failed return consumes the evidence too: the driver may already
 * have coalesced the node even if VirtualFreeEx left the VA accessible. */
static inline int pool_return_vid061(OASISPool *p,const OASISFrame *f,
    I30DspPages *in,I30DspPages *out,unsigned shift)
{
    if (!p || !in || !out || !pool_matches(p,f) || p->scan || p->released ||
        p->lease.state!=I30_RETIRE) return 0;
    int ok=pool_release_ce061(p,f,in,out,shift,oasis_vid061_drop_locked);
    if (!ok) pool_fail(p);
    /* Neither an unlocked span nor one with uncertain ownership may
     * be offered again as evidence of a live lock. Keep VA/PA for audit. */
    in->locked=out->locked=0;
    in->pfns=out->pfns=0;
    return ok;
}
#endif
