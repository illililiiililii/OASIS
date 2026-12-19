/* OASIS .061 ARM32. No access to pixel bytes or DMA registers.
 * COREDLL ordinal 527, 0x16958. The stock caller at 0x1b0fc passes
 * 28 bytes and consumes BaseAddress, RegionSize and State at 0,12,16.
 * VirtualQuery only describes the current process, never physical fences. */
#ifndef OASIS_DSP_VM_H
#define OASIS_DSP_VM_H
#include <stdint.h>
typedef struct {
    uint32_t base, allocation, allocation_protect, bytes, state, protect, type;
} OASISRegion;
typedef uint32_t (*OASISQuery)(const void *, OASISRegion *, uint32_t);
enum { OASIS_COMMITTED=0x1000, OASIS_FREE=0x10000 };
#ifdef OASIS_CE061_VM
extern uint32_t VirtualQuery(const void *, OASISRegion *, uint32_t);
#endif

/* Entire range must be committed to the original VA before handing
 * it back. Afterward even a reserved page is a failure. A conservative
 * refusal also covers a region which got reallocated during the call. */
static inline int oasis_vm_range(OASISQuery query,uint32_t va,uint32_t span,uint32_t want)
{
    if (!query || !va || !span || ((va|span)&4095u) || span>0x600000 ||
        va>UINT32_MAX-span || (want!=OASIS_COMMITTED && want!=OASIS_FREE)) return 0;
    uint32_t end=va+span;
    for (uint32_t at=va;at<end;) {
        OASISRegion m={0};
        if (query((const void *)(uintptr_t)at,&m,sizeof(m))!=sizeof(m) ||
            m.state!=want || m.base!=at || !m.bytes || (m.bytes&4095u) ||
            m.bytes>UINT32_MAX-at) return 0;
        if (want==OASIS_COMMITTED && (m.allocation!=va || m.bytes>end-at ||
            (m.protect&0x1ffu)!=4u)) return 0;
        if (m.bytes>=end-at) return 1;
        at+=m.bytes;
    }
    return 0;
}
#endif
