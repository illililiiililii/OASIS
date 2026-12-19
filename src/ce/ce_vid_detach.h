/* OASIS .061 detached display path. No default producer or VID activation.
 * The single worker owns a separate fixed-size packet outside VIDEO.
 * A non-recycled display grant must be invalidated on *any* preemption,
 * even if the same HWND returns. Never call the presenter under a VID lock. */
#ifndef OASIS_VID_DETACH_H
#define OASIS_VID_DETACH_H
#include "ce_vid_return.h"
#include "experiments/ce_dsp_video.h"

typedef struct {
    OASISPacket packet;
    uint64_t grant;
    unsigned sending;
} OASISDelivery;
enum OASISDetach {
    OASIS_ISOLATED=-1, OASIS_HELD=0, OASIS_RETURNED=1,
    OASIS_RETURNED_COPY=2, OASIS_REBOUND_COPY=3
};

/* Call under the existing exclusive pool lock. next_bytes != 0 keeps the
 * allocation for a subsequent AU. With zero, caller must have stopped all
 * new submissions, including other VID users. No DSP/DSS wait on this path.
 * For an outstanding writer, done must come from the producer authority,
 * never from a timer, a VID return or a display notification. */
static inline enum OASISDetach pool_detach_vid061(
    OASISPool *p,const OASISFrame *f,I30DspPages *in,I30DspPages *out,unsigned shift,
    const OASISCompletion *done,OASISCache invalidate,OASISGranted granted,
    OASISDelivery *delivery,uint64_t grant,unsigned next_bytes,OASISFrame *next)
{
    if (!p || !in || !out || !pool_matches(p,f)) return OASIS_HELD;
    if (p->lease.state==I30_DMA)
        pool_retired_writer(p,f,in,out,shift,invalidate,done);
    if (p->lease.state==I30_QUARANTINE) return OASIS_ISOLATED;
    if (p->scan || p->released) return OASIS_HELD;
    int copied=0;
    if (p->lease.state==I30_READY) {
        if (!delivery || delivery->grant || delivery->sending || !grant || !granted ||
            (next_bytes && (!next || next_bytes>p->lease.src_span))) return OASIS_HELD;
        I30DdrawCopy copy;
        copied=pool_snapshot(p,f,in,out,shift,&delivery->packet,sizeof(delivery->packet),
                             granted,&copy);
    }
    if (p->lease.state!=I30_RETIRE) return OASIS_HELD;
    if (next_bytes) {
        /* A loss during the copy cancels handoff. Keep both pins until the
         * stop path comes back with next_bytes=0. Never publish a partial. */
        if (!copied || !pool_next_au(p,f,in,out,shift,next_bytes,granted,next))
            return OASIS_HELD;
        delivery->grant=grant;
        return OASIS_REBOUND_COPY;
    }
    if (!pool_return_vid061(p,f,in,out,shift)) return OASIS_ISOLATED;
    if (!copied) return OASIS_RETURNED;
    delivery->grant=grant;
    return OASIS_RETURNED_COPY;
}

/* Serialized owner only. Consume before entering reentrant WinCE IPC.
 * No retry with stale pixels after a busy overlay, yield or grant change.
 * The presenter must recheck the live surface at Lock and again at Show. */
typedef uint64_t (*OASISLiveGrant)(void *);
static inline int oasis_send_detached(OASISDelivery *d,void *ctx,
                                      OASISLiveGrant live,I30DspPresentUyvy present)
{
    if (!d || d->sending || !d->grant) return 0;
    uint64_t token=d->grant;
    d->sending=1;
    d->grant=0;
    int result=-1;
    if (live && present && live(ctx)==token) {
        result=present(ctx,&d->packet.shape,(const uint8_t *)d->packet.pixels);
        if (live(ctx)!=token) result=-1;
    }
    d->sending=0;
    return result;
}
#endif
