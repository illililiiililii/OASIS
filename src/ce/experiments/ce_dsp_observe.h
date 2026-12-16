/* Read-only .061 diagnostics. No completion callback, MMIO, mutable lease
 * or success result. Consume a serialized snapshot, never live IO pointers. */
#ifndef I30_CE_DSP_OBSERVE_H
#define I30_CE_DSP_OBSERVE_H
#include "ce_dsp_lease.h"

typedef struct {
    uint32_t handle, slot; /* local handle and returned VID slot */
    uint32_t src, dst, bytes; /* returned request */
    uint32_t ioctl_ok, status, codec_status;
    uint32_t hide_called, hide_hr; /* DirectDraw, only when captured */
} I30StockObservation;

enum {
    I30_NO_GLOBAL_OWNER = 1, I30_NO_DMA_FENCE = 2, I30_NO_SCAN_FENCE = 4,
    I30_NO_UNMAP_PROOF = 8, I30_MISSING_SAMPLE = 16, I30_LOCAL_MISMATCH = 32,
    I30_REQUEST_MISMATCH = 64, I30_DECODE_ERROR = 128,
    I30_CODEC_STATUS_65 = 256, I30_HIDE_UNKNOWN = 512, I30_HIDE_FAILED = 1024,
    I30_NO_ACTIVE_FRAME = 2048
};

static inline unsigned i30_stock_blockers(const I30Lease *l,
                                           const I30StockObservation *o)
{
    /* No .061 field below carries a cross-process epoch, last writer,
     * last scan or verified unmap. A clean sample still lacks all four. */
    unsigned why = I30_NO_GLOBAL_OWNER | I30_NO_DMA_FENCE |
                   I30_NO_SCAN_FENCE | I30_NO_UNMAP_PROOF;
    if (!l || !o)
        return why | I30_MISSING_SAMPLE;
    if (l->state != I30_DMA && l->state != I30_READY && l->state != I30_SCAN)
        why |= I30_NO_ACTIVE_FRAME;
    if (l->key.handle != o->handle || l->key.slot != o->slot)
        why |= I30_LOCAL_MISMATCH;
    if (l->src != o->src || l->dst != o->dst || l->bytes != o->bytes)
        why |= I30_REQUEST_MISMATCH;
    if (!o->ioctl_ok || o->status || (o->codec_status && o->codec_status != 0x65))
        why |= I30_DECODE_ERROR;
    if (o->codec_status == 0x65)
        why |= I30_CODEC_STATUS_65;
    if (!o->hide_called)
        why |= I30_HIDE_UNKNOWN;
    else if (o->hide_hr & 0x80000000u)
        why |= I30_HIDE_FAILED;
    return why;
}
#endif
