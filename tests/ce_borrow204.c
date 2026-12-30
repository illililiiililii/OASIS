/* Cortex-A8 differential test. The caller provides queue contents and scratch space.
 * The synchronous write copies only the advertised span into independent storage. */
#include "../src/ce/experiments/ce_pcm_queue.h"

static __attribute__((noipa)) int write_span(I30PcmQueue *q, const uint8_t *p,
                                               size_t n, unsigned mode)
{
    uint8_t *sink=(uint8_t *)0x240000;
    if (!q->active || q->selected!=2 || q->used[1]!=n) return -1;
    if (mode==2) return i30_pcm_stop(q,2U) ? -1 : 2;
    if (mode==1) return 1;
    for (size_t i=0;i<n;++i) sink[i]=p[i];
    return 0;
}

int exercise(I30PcmQueue *q, unsigned mode)
{
    uint64_t ticket;
    size_t n;
    const uint8_t *p;
#ifdef BORROW204
    if (i30_pcm_borrow_guide(q,&ticket,&p,&n)!=1) return 10;
    if (p!=q->pcm[1]) return 11;
#else
    uint8_t *out=(uint8_t *)0x220000;
    if (i30_pcm_prepare_mask(q,out,I30_MIX_BLOCK_BYTES,&ticket,2U)!=1) return 10;
    n=q->used[1];
    p=out;
#endif
    int result=write_span(q,p,n,mode);
    if (result<0 || result!=(int)mode) return 12;
    if (i30_pcm_finish(q,ticket,result==0)!=(mode==2 ? -1 : 0)) return 13;
    if (i30_pcm_finish(q,ticket,1)!=-1) return 14;
    return 0;
}
