/* OASIS, C64x+ producer side, not an ARM/WinCE cache flush.
 * Not linked to stock firmware. No address discovery or raw MMIO stores.
 * TI SPRUF98Y 14.4.3.4.6, tables 14-199 and 14-559; SPRZ278F 3.1.1.13.
 */
#ifndef OASIS_UYVY_PUBLISH_H
#define OASIS_UYVY_PUBLISH_H
#include <stdint.h>

enum { OASIS_BAND_BYTES=160*1600, OASIS_VIDEO_BYTES=3*OASIS_BAND_BYTES };
#if defined(_WIN32_WCE)
#error Never issue a producer operation from the consumer
#endif

/* DSP VA of an already validated and exclusively owned contiguous
 * 800x480 UYVY span. Never substitute the ARM VA or a physical address. */
static inline int oasis_uyvy_band(uint32_t base, uint32_t size, unsigned i,
                                  uint32_t *address, uint32_t *bytes)
{
    if (!base || (base & 127u) || size != OASIS_VIDEO_BYTES ||
        base > UINT32_MAX - size || i >= 3 || !address || !bytes || address==bytes)
        return 0;
    *address=base+i*OASIS_BAND_BYTES;
    *bytes=OASIS_BAND_BYTES;
    return 1;
}

#if defined(_TMS320C6X) || defined(OASIS_PUBLISH_COMPILE_ONLY)
/* No default definitions. The DSP BSP must supply a reviewed link map
 * and statically reserve a read-only, noncached word on the SAME DDR
 * target as VIDEO, outside all buffers. MAR must correspond to that word.
 * No register, stack or function addresses come from an AA request.
 * Supervisor must hold exclusive cache-engine ownership and fixed mappings
 * through the last read. Bit 15 must already be set before rendering.
 * Do not change it at runtime.
 */
extern volatile const uint32_t oasis_licfg0, oasis_ddr_probe_mar;
extern volatile const uint32_t oasis_ddr_probe, oasis_l2wiwc;
/* .061 range service convention A4=base B4=bytes A6=wait. No status
 * inferred from its return register. Requires a vendor-approved binding.
 * Never call under an ARM lock or on the camera path. The service may
 * wait indefinitely; an external timeout means quarantine, never success. */
extern void oasis_cache_wbinv_wait(uint32_t, uint32_t, unsigned);

typedef struct {
    uint32_t base, expected;
} OasisProducer;

static inline int oasis_producer_policy(void)
{
    return (oasis_licfg0 & 0x8000u) && !(oasis_ddr_probe_mar & 1u);
}

/* DSP-private state. One call before the first store, no interleaving.
 * expected is the BSP's immutable probe pattern, not a DMA status. */
static inline int oasis_before_render(OasisProducer *s,uint32_t va,uint32_t n,uint32_t expected)
{
    uint32_t addr,bytes;
    if (!s || s->base || !oasis_uyvy_band(va,n,0,&addr,&bytes) ||
        !oasis_producer_policy() || oasis_ddr_probe!=expected) return 0;
    s->expected=expected;
    s->base=va;
    return 1;
}

/* Call after the very last CPU store, with all other writers excluded.
 * Stock mailbox post must not precede this result. A one is ONLY the
 * CPU write-back step, not proof of no retained references, EDMA or
 * DSS retirement. Do not derive a CE OASISCompletion from it alone. */
static inline int oasis_after_render(OasisProducer *s)
{
    uint32_t base,addr,bytes;
    unsigned i;
    if (!s || !s->base) return 0;
    base=s->base;
    s->base=1; /* poison until the final dependent read succeeds */
    for (i=0;i<3;++i) {
        if (!oasis_uyvy_band(base,OASIS_VIDEO_BYTES,i,&addr,&bytes) ||
            !oasis_producer_policy() || oasis_l2wiwc) return 0;
        oasis_cache_wbinv_wait(addr,bytes,1u);
        if (oasis_l2wiwc) return 0;
    }
    /* Volatile load with a real result dependency before notifying ARM.
     * A cached command-ring access or an ARM DSB cannot substitute. */
    if (!oasis_producer_policy()) return 0;
    if (oasis_ddr_probe!=s->expected) return 0;
    /* A matching word is not sufficient if the mapping or engine state
     * changed during that read. Keep the producer quarantined on either
     * observation. Exclusive ownership remains mandatory throughout. */
    if (!oasis_producer_policy() || oasis_l2wiwc) return 0;
    s->base=0;
    return 1;
}
#endif
#endif
