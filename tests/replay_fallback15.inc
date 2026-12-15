#if defined(I30_DEVICE_BUILD) || defined(I30_VIDEO_WORKER)
#error Private synchronous DSP replay test only
#endif

/* Metadata indexes complete, accepted pictures only. Never split unknown
 * history or turn a replay into a visible picture or a wire ACK. */
static void remember15(I30DspVideo *video, unsigned length, int restart)
{
    if (restart) {
        video->au_count = 0;
        video->aggregate = 0;
    }
    if (video->aggregate || video->au_count >= 4U || !length || length > 524288U) {
        video->aggregate = 1;
        return;
    }
    video->au_bytes[video->au_count++] = length;
}

static int replay15(I30DspVideo *video, void *context, I30DspSoftwareDecode software)
{
    if (!video->history_size)
        return 0;
    if (!video->history || video->history_size > video->history_capacity ||
        video->au_count > 4U)
        return -1;
    if (video->aggregate || !video->au_count)
        return software(context,video->history,video->history_size,0);
    unsigned off = 0;
    for (unsigned i=0;i<video->au_count;++i) {
        unsigned n = video->au_bytes[i];
        if (!n || n>524288U || n>video->history_size-off)
            return -1;
        off += n;
    }
    if (off != video->history_size)
        return -1;
    off = 0;
    for (unsigned i=0;i<video->au_count;++i) {
        unsigned n = video->au_bytes[i];
        /* Private callback variant -1 denotes one non-visible replay AU.
         * Both ends of this callback are patched together in fallback15g. */
        if (software(context,video->history+off,n,-1)<0)
            return -1;
        off += n;
    }
    return 0;
}
