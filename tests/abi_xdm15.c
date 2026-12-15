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

/* For one complete AU. Serialize the display queue separately. */
int accept15(Ledger *s,uint32_t epoch,int status,int32_t bytes,
             const IVIDDEC2_OutArgs *o)
{
    if (!s || !epoch || epoch!=s->epoch || s->failed) return 0;
    if (status || !o || o->size!=(XDAS_Int32)sizeof(*o) || bytes<=0 ||
        o->bytesConsumed!=bytes || o->decodedBufs.extendedError) {
        s->failed=1;
        return 0;
    }
    int32_t ids[IDS], freed[IDS];
    for (unsigned i=0;i<IDS;i++) {
        ids[i]=(!i || ids[i-1]) ? o->outputID[i] : 0;
        freed[i]=(!i || freed[i-1]) ? o->freeBufID[i] : 0;
    }
    return complete15(s,epoch,ids,freed,o->outBufsInUseFlag);
}
