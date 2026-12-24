/* One session, one ADTS frame. Only the owner touches TLS, mixer, ACKs,
 * decoder startup/stop and focus. Join before unloading the decoder. */
#if defined(I30_DEVICE_BUILD) || !defined(OASIS_STAGE64) || !defined(OASIS_COMPACT54)
#error Independent AAC trial is for the pinned PC profile only
#endif
typedef struct Decode65 {
    CE_HANDLE thread, ready, done, stop;
    int (*step)(const uint8_t *, unsigned, unsigned, int16_t *);
    int16_t *output;
    unsigned bytes, session, slot, start, pending;
    int result;
#ifdef OASIS_LC78
    uint8_t input[LC78_CAPACITY+1]; /* queue65 reserves the last byte */
#else
    uint8_t input[8192]; /* one ADTS frame (13-bit frame_length) */
#endif
} Decode65;

static uint32_t decode65(void *opaque)
{
    Decode65 *job = opaque;
    for (;;) {
        unsigned state = WaitForSingleObject(job->ready, 250);
        if (WaitForSingleObject(job->stop, 0) != 258U) return 0;
        if (state == 258U) continue;
        if (state) return 1;
        o50(78, 4, job->slot, job->bytes);
        job->result = job->step(job->input, job->bytes, 1, job->output);
        o50(79, 4, job->slot, job->result);
        if (!SetEvent(job->done)) return 1;
    }
}

static void join65(Decode65 *job)
{
    if (!job) return;
    if (job->thread) {
        SetEvent(job->stop);
        SetEvent(job->ready);
        /* Never free the reserved FIFO tail or unload LC under step(). */
        while (WaitForSingleObject(job->thread, 250) != 0) {}
        CloseHandle(job->thread);
        o50(80, 4, job->pending, 0);
    }
    if (job->ready) CloseHandle(job->ready);
    if (job->done) CloseHandle(job->done);
    if (job->stop) CloseHandle(job->stop);
    LocalFree(job);
}

static Decode65 *open65(void)
{
    Decode65 *job = LocalAlloc(0x40, sizeof(*job));
    if (!job) return 0;
    job->ready = CreateEventW(0, 0, 0, 0);
    job->done = CreateEventW(0, 0, 0, 0);
    job->stop = CreateEventW(0, 1, 0, 0);
    if (job->ready && job->done && job->stop)
        job->thread = CreateThread(0, 0, decode65, job, 0, 0);
    if (job->thread) return job;
    join65(job);
    return 0;
}

static int queue65(Decode65 *job, LC50 *lc, unsigned session, unsigned slot,
                   const uint8_t *input, unsigned bytes, int16_t *output)
{
    if (!job || job->pending || !bytes || bytes >= sizeof(job->input)) return 0;
    __builtin_memcpy(job->input, input, bytes);
    job->step = lc->step;
    job->session = session;
    job->slot = slot;
    job->output = output;
    job->bytes = bytes;
    job->start = GetTickCount();
    job->pending = 1;
    return SetEvent(job->ready);
}
