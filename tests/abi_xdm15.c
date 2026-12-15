/* Off-target only, compile against the user's TI headers. No OEM IDs inferred. */
#include <xdc/std.h>
#include <ti/xdais/dm/ividdec2.h>
#include <stddef.h>
#include <stdint.h>
#include "xdm15.c"

_Static_assert(IVIDDEC2_MAX_IO_BUFFERS==IDS, "XDM vector width changed");
_Static_assert(sizeof(void*)==4 && sizeof(XDAS_Int32)==4,"Expected ARM32");
const uint32_t dimensions15[] = {
    sizeof(IVIDDEC2_InArgs),offsetof(IVIDDEC2_InArgs,inputID),
    sizeof(IVIDDEC2_OutArgs),offsetof(IVIDDEC2_OutArgs,outputID),
    offsetof(IVIDDEC2_OutArgs,decodedBufs),offsetof(IVIDDEC2_OutArgs,displayBufs),
    offsetof(IVIDDEC2_OutArgs,freeBufID),offsetof(IVIDDEC2_OutArgs,outBufsInUseFlag),
    sizeof(IVIDEO1_BufDesc)
};

/* Restricted fixture: one tightly packed 800x480 buffer per lease.
 * A matching descriptor is NOT permission to scan out. Pixel byte order,
 * cache ownership and the display fence must be established separately. */
static int packed15(const Entry *slot,const IVIDEO1_BufDesc *pic,uint32_t base)
{
    return base && !(base&31U) && base<=UINT32_MAX-768000U &&
           slot && slot->flags==CODEC && pic->numBufs==1 &&
           pic->frameWidth==800 && pic->frameHeight==480 &&
           pic->framePitch==1600 && pic->chromaFormat==XDM_YUV_422ILE &&
           pic->contentType==IVIDEO_PROGRESSIVE && !pic->repeatFrame &&
           !pic->extendedError && pic->frameStatus==IVIDEO_FRAME_NOERROR &&
           (uintptr_t)pic->bufDesc[0].buf==base && pic->bufDesc[0].bufSize==768000;
}

typedef struct { IVIDDEC2_OutArgs reply; uint32_t bases[POOL]; } Fixture15;

/* For one complete AU. Serialize the display queue separately. */
int accept15(Ledger *s,uint32_t epoch,int status,int32_t bytes,
             const Fixture15 *f)
{
    const IVIDDEC2_OutArgs *o=f ? &f->reply : NULL;
    if (!s || !epoch || epoch!=s->epoch || s->failed) return 0;
    if (status || !o || o->size!=(XDAS_Int32)sizeof(*o) || bytes<=0 ||
        o->bytesConsumed!=bytes || o->decodedBufs.extendedError) {
        s->failed=1;
        return 0;
    }
    int32_t ids[IDS], freed[IDS];
    for (unsigned i=0;i<IDS;i++) {
        ids[i]=(!i || ids[i-1]) ? o->outputID[i] : 0;
        if (ids[i]) {
            Entry *slot=lookup15(s,ids[i]);
            if (!slot || !packed15(slot,&o->displayBufs[i],f->bases[slot-s->slot])) {
                s->failed=1;
                return 0;
            }
        }
        freed[i]=(!i || freed[i-1]) ? o->freeBufID[i] : 0;
    }
    return complete15(s,epoch,ids,freed,o->outBufsInUseFlag);
}
