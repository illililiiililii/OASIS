/* .061 VIDEO preflight only. Caller holds both independent page locks
 * throughout submission and retirement. Never use the VID BOOL as lock status.
 * Does not prove ownership, translation inside VID, or DMA completion. */
#ifndef I30_CE_DSP_PAGES_H
#define I30_CE_DSP_PAGES_H
#include <stdint.h>

typedef struct {
    uint32_t va, pa, capacity, count;
    const uint32_t *pfns;
    int locked;
} I30DspPages;

/* Restrict this profile to aligned, dedicated 4 KiB pages. The shift
 * comes from the OS, not a baked-in assumption that a PFN is PA >> 12. */
static inline int i30_dsp_pages_valid(const I30DspPages *p, uint32_t need,
                                      unsigned shift)
{
    uint32_t i;
    if (!p || p->locked != 1 || !p->pfns || !need || p->capacity < need ||
        !p->va || ((p->va | p->pa | p->capacity) & 4095u) ||
        p->va > UINT32_MAX - p->capacity ||
        p->pa < 0x83600000u || p->pa >= 0x83c00000u ||
        p->capacity > 0x83c00000u - p->pa ||
        p->count != p->capacity / 4096u || shift > 12u)
        return 0;
    for (i = 0; i < p->count; ++i)
        if (p->pfns[i] != ((p->pa + i * 4096u) >> shift))
            return 0;
    return 1;
}

static inline int i30_dsp_video_pair(const I30DspPages *in, uint32_t bytes,
                                     const I30DspPages *out, unsigned shift)
{
    if (!i30_dsp_pages_valid(in, bytes, shift) ||
        !i30_dsp_pages_valid(out, 1600u * 480u, shift))
        return 0;
    return (in->pa + in->capacity <= out->pa || out->pa + out->capacity <= in->pa) &&
           (in->va + in->capacity <= out->va || out->va + out->capacity <= in->va);
}
#endif
