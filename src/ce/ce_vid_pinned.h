/* OASIS .061 BSP-only encode for a future exclusive decoder owner.
 * Build the stock 64-byte command from full-span pin results. No second,
 * unchecked per-page translation. This is NOT a userspace send interface.
 * Requires a genuine initialized codec-6 slot, matching buffer lifetime,
 * and a trusted transport that can enforce exclusion and retirement. */
#ifndef OASIS_VID_PINNED_H
#define OASIS_VID_PINNED_H
#include "ce_dsp_pool.h"

typedef struct { uint32_t word[16]; } OASISVidTx;
_Static_assert(sizeof(OASISVidTx)==64, ".061 decode tx");

/* Use instead of the public VID_DECODE path, never both. Caller holds
 * system ownership and pool lock. tx is fresh private CPU memory, never
 * a shared ring alias. Only the pinned 800x480 UYVY profile is supported. */
static inline int pool_prepare_pinned061(OASISPool *p,const OASISFrame *f,
    const I30DspPages *in,const I30DspPages *out,unsigned shift,
    OASISCache clean,OASISCache prepare,uint64_t work,OASISVidTx *tx)
{
    if (!tx) return 0;
    *tx=(OASISVidTx){0};
    OASISVid061 request;
    if (!p || !in || !out ||
        !pool_publish(p,f,in,out,shift,clean,prepare,work,&request)) return 0;
    /* videodev+999c and +9af8. No untrusted request PAs or stale CSC.
     * +0x28 packs a zero halfword followed by the slot at +0x2a. */
    tx->word[0]=0x803;
    tx->word[1]=p->lease.dst;
    tx->word[3]=p->lease.src;
    tx->word[4]=request.input_size;
    tx->word[10]=request.slot<<16;
    tx->word[11]=request.pitch;
    return 1;
}
/* Consume only a private, immutable post-bridge response, not bare shared
 * memory. Work attribution by a trusted owner is mandatory: no generation
 * number is carried by .061. +4/+20/+24 are the fields consumed by the
 * original +9b68. +10/+12 are provisional geometry from the stock traces.
 * Keep unknown geometry or retained/partial AUs out of the presenter. */
typedef struct { uint32_t word[12]; } OASISVidRx;
_Static_assert(sizeof(OASISVidRx)==48, ".061 decode rx");

static inline int oasis_vid061_payload(const OASISVidRx *rx,unsigned bytes,
    unsigned width,unsigned height,unsigned input)
{
    return rx && bytes==sizeof(*rx) && rx->word[0]==0x4803 &&
        !(rx->word[1]&0xffffu) && (rx->word[2]>>16)==width &&
        (rx->word[3]&0xffffu)==height && (rx->word[5]&0xffffu)<=1 &&
        input && rx->word[6]==input;
}

static inline int pool_receive_pinned061(OASISPool *p,const OASISFrame *f,
    uint64_t work,const OASISVidRx *rx,unsigned bytes)
{
    if (!p || !pool_matches(p,f) || p->lease.state!=I30_DMA ||
        !work || work!=p->submission || p->reply) return 0;
    if (!oasis_vid061_payload(rx,bytes,800,480,p->lease.bytes))
        return pool_fail(p);
    /* Still DMA. Only the separate hardware writer fence can retire it. */
    p->reply=1;
    return 1;
}
#endif
