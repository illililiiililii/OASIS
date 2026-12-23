/* PC only. No wire, display, driver or decoder pointers leave this callback.
 * One CPU-owned snapshot per worker, transferred by ready/done. */
#if defined(I30_DEVICE_BUILD) || !defined(OASIS_FUSION58) || !defined(OASIS_PEER70)
#error split70 requires the isolated fusion peer experiment
#endif
static int capture70(VideoWorker *job, const I30VideoGeometry *g, const uint8_t *src, unsigned format)
{
    if (!g || !src || !job->snapshot || job->format || g->coded_w != 800 || g->coded_h != 480 ||
        g->left || g->top || g->width != 800 || g->height != 480 ||
        WaitForSingleObject(job->revoked,0) != 258U)
        return -1;
    *job->snapshot = *g;
    __builtin_memcpy(job->snapshot+1,src,format==1 ? 768000U : 576000U);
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
