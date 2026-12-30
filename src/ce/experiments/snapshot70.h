/* PC only. No wire, display, driver or decoder pointers leave this callback.
 * One CPU-owned snapshot per worker, transferred by ready/done. */
#if defined(I30_DEVICE_BUILD) || !defined(OASIS_FUSION58) || !defined(OASIS_PEER70)
#error split70 requires the isolated fusion peer experiment
#endif
#ifdef OASIS_PLANE89
#if !defined(OASIS_PC_SW88) || !defined(OASIS_SPLIT70)
#error Only use the isolated SW88 peer
#endif
extern int ff10_present_packet(uint8_t *, unsigned);
#endif

#ifdef OASIS_PACK106
#include "pack106.h"
#endif

static int capture70(VideoWorker *job, const I30VideoGeometry *g, const uint8_t *src, unsigned format)
{
#ifdef OASIS_PLANE89
    if (format!=2) return -1; /* This worker has no packed capacity. */
#else
    if (!src) return -1;
#endif
    if (!g || !job->snapshot || job->format || g->coded_w != 800 || g->coded_h != 480 ||
        g->left || g->top || g->width != 800 || g->height != 480 ||
        WaitForSingleObject(job->revoked,0) != 258U)
        return -1;
#ifdef OASIS_PLANE89
    /* FF10's strided planes are valid only inside this callback. A null
     * source requests that view. No decoder pointer or GDI call escapes. */
    if (!src) {
#ifdef OASIS_PACK106
        if (job->prefer_packed && ff10_uy92(job->decoder,(uint8_t *)(job->snapshot+1))) {
            if (WaitForSingleObject(job->revoked,0)!=258U) return -1;
            *job->snapshot=*g;
            job->format=1;
            return 1;
        }
#endif
        if (!ff10_present_packet((uint8_t *)(job->snapshot+1),576000U)) {
            job->format=3;
            return -1;
        }
    } else
        __builtin_memcpy(job->snapshot+1,src,576000U);
    *job->snapshot = *g;
#else
    *job->snapshot = *g;
    __builtin_memcpy(job->snapshot+1,src,format==1 ? 768000U : 576000U);
#endif
    job->format = format;
    return 1;
}

static int packed70(void *job, const I30VideoGeometry *g, const uint8_t *src)
{
    return capture70(job,g,src,1);
}

static int planar70(void *job, const I30VideoGeometry *g, const uint8_t *src)
{
    return capture70(job,g,src,2);
}
