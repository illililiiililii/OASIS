/* OASIS .061 worker -> stock VID_DECODE. No DSP open or default backend.
 * DO NOT link into the APP without system-wide ownership, an initialized
 * decoder, a real writer retirement provider and a preemptible presenter.
 * .061 also ignores an internal page query failure. Do not use its raw
 * dispatch on an uncorrected platform.
 * This is the compressed AU path only, not an indication of pixel validity. */
#ifndef OASIS_CE_VID_WORK_H
#define OASIS_CE_VID_WORK_H
#include "ce_vid_detach.h"

typedef struct {
    /* A single owner serializes claim, prepare, revoke and retirement.
     * No callback here may take a lock held by the camera/UI thread. */
    void (*enter)(void *);
    void (*leave)(void *);
    void *owner;
    OASISCache clean, prepare_output;
} OASISVidWorker;

enum OASISPosted { OASIS_VID_FAULT=-1, OASIS_VID_NOT_SENT=0, OASIS_VID_WAIT=1 };

/* One worker, with the AU already assembled directly into the pinned input.
 * All references, handle and mappings must outlive the call, including a
 * synchronous timeout. No new allocation, copy of pixels, or display lock.
 * A failed or ambiguous request cannot be retried on this pool. */
static inline enum OASISPosted oasis_vid061_decode(const OASISVidWorker *w,
    OASISPool *p, OASISFrame f, const I30DspPages *in,const I30DspPages *out,
    unsigned shift,uint64_t work)
{
    if (!w || !w->enter || !w->leave || !p || !in || !out)
        return OASIS_VID_NOT_SENT;
    OASISVid061 req;
    uint32_t status=UINT32_MAX;
    w->enter(w->owner);
    if (!pool_publish(p,&f,in,out,shift,w->clean,w->prepare_output,work,&req)) {
        int fault=p->lease.state==I30_QUARANTINE;
        w->leave(w->owner);
        return fault ? OASIS_VID_FAULT : OASIS_VID_NOT_SENT;
    }
    /* Commit as outstanding BEFORE releasing the lock. A racing rear/DMB
     * revoke is permanent for this work. Never wait for VID on that path. */
    w->leave(w->owner);
    int ok=DeviceIoControl((CE_HANDLE)(uintptr_t)f.key.handle,0x22080c,
                           &req,sizeof(req),&status,sizeof(status),0,0);
    w->enter(w->owner);
    int metadata=pool_vid_reply(p,&f,work,&req,ok,status);
    w->leave(w->owner);
    /* Even WAIT requires a distinct matching completion in pool_detach_vid061.
     * No retirement on BOOL, slot, reply opcode, or any IRQ alone. */
    return metadata ? OASIS_VID_WAIT : OASIS_VID_FAULT;
}
#endif
