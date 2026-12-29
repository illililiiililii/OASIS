/* One session, one ADTS frame. Only the owner touches TLS, mixer, ACKs,
 * decoder startup/stop and focus. Join before unloading the decoder. */
#if defined(I30_DEVICE_BUILD) || !defined(OASIS_STAGE64) || !defined(OASIS_COMPACT54)
#error Independent AAC trial is for the pinned PC profile only
#endif
#if defined(OASIS_GAP92) && (defined(OASIS_PRIME92) || !defined(OASIS_JOIN89))
#error Gap test requires an independent guarded worker
#endif
#if (defined(OASIS_PRIME92) || defined(OASIS_GAP92)) && (defined(OASIS_YIELD89) || defined(OASIS_INLINE90))
#error Exclusive PC worker trial
#endif
#if (defined(OASIS_YIELD89) || defined(OASIS_PRIME92)) && !defined(OASIS_JOIN89)
#error One scheduling yield requires the PC worker retirement checks
#endif
#ifdef OASIS_JOIN89
#if !defined(OASIS_PC_SW88) || !defined(OASIS_PLANE89)
#error AAC close trial requires the PC SW plane candidate
#endif
int32_t InterlockedCompareExchange(volatile int32_t *,int32_t,int32_t);
int32_t InterlockedExchange(volatile int32_t *,int32_t);
#endif
typedef struct Decode65 {
    CE_HANDLE thread, ready, done;
#ifdef OASIS_JOIN89
    volatile int32_t retiring;
#else
    CE_HANDLE stop;
#endif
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

#ifdef OASIS_INLINE90
#if !defined(OASIS_JOIN89) || defined(OASIS_YIELD89)
#error PC SW owner-only AAC comparison requires the guarded build
#endif
/* The single CE execution core may spend much longer scheduling a second
 * worker than decoding one AU. Keep video asynchronous and the same one-slot
 * publication barrier. Neither TLS storage nor an event is retained. */
static Decode65 *open65(void)
{
    return LocalAlloc(0x40, sizeof(Decode65));
}

static void join65(Decode65 *job)
{
    if (job) LocalFree(job);
}

static int queue65(Decode65 *job, LC50 *lc, unsigned session, unsigned slot,
                   const uint8_t *input, unsigned bytes, int16_t *output)
{
    if (!job || job->pending || !lc || !lc->step || !input || !output ||
        !bytes || bytes >= sizeof(job->input)) return 0;
    job->session = session;
    job->slot = slot;
    job->output = output;
    job->bytes = bytes;
    job->start = GetTickCount();
    job->pending = 1;
    o50(78, 4, slot, bytes);
    job->result = lc->step(input, bytes, 1, output);
    o50(79, 4, slot, job->result);
#ifdef OASIS_FAIR90
    /* Yield only when the AU is complete. A runnable picture worker
     * gets a chance before the owner asks for another audio credit. */
    if (job->result == 4096) Sleep(0);
#endif
    return job->result == 4096;
}
#else
static uint32_t decode65(void *opaque)
{
    Decode65 *job = opaque;
    for (;;) {
        unsigned state = WaitForSingleObject(job->ready, 250);
#ifdef OASIS_JOIN89
        /* Check even after a timed or failed wake. The owner publishes
         * shutdown before waking, so a stale AU cannot be reissued. */
        if (InterlockedCompareExchange(&job->retiring,0,0)) return 0;
#else
        if (WaitForSingleObject(job->stop, 0) != 258U) return 0;
#endif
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
#ifdef OASIS_JOIN89
        InterlockedExchange(&job->retiring,1);
#else
        SetEvent(job->stop);
#endif
        SetEvent(job->ready);
        /* Never free the reserved FIFO tail or unload LC under step(). */
#ifdef OASIS_JOIN89
        for (;;) {
            unsigned state=WaitForSingleObject(job->thread,250);
            if (!state) break;
            /* Failure is not proof of termination. Throttle errors while
               retaining ownership; never recycle the worker on a timeout. */
            if (state!=258U) Sleep(250);
        }
#else
        while (WaitForSingleObject(job->thread, 250) != 0) {}
#endif
        CloseHandle(job->thread);
        o50(80, 4, job->pending, 0);
    }
    if (job->ready) CloseHandle(job->ready);
    if (job->done) CloseHandle(job->done);
#ifndef OASIS_JOIN89
    if (job->stop) CloseHandle(job->stop);
#endif
    LocalFree(job);
}

static Decode65 *open65(void)
{
    Decode65 *job = LocalAlloc(0x40, sizeof(*job));
    if (!job) return 0;
#ifdef OASIS_PRIME92
    /* START rejects the high bit. Session zero is valid. */
    job->session = ~0U;
#endif
    job->ready = CreateEventW(0, 0, 0, 0);
    job->done = CreateEventW(0, 0, 0, 0);
#ifdef OASIS_JOIN89
    if (job->ready && job->done)
#else
    job->stop = CreateEventW(0, 1, 0, 0);
    if (job->ready && job->done && job->stop)
#endif
        job->thread = CreateThread(0, 0, decode65, job, 0, 0);
    if (job->thread) return job;
    join65(job);
    return 0;
}

static int queue65(Decode65 *job, LC50 *lc, unsigned session, unsigned slot,
                   const uint8_t *input, unsigned bytes, int16_t *output)
{
    if (!job || job->pending || !bytes || bytes >= sizeof(job->input)) return 0;
#ifdef OASIS_PRIME92
    /* Only on the first AU of a new worker or changed START ID. Keep
     * sustained audio, FIFO publication and all credits on the old path. */
    const int first = job->session != session;
#endif
    __builtin_memcpy(job->input, input, bytes);
    job->step = lc->step;
    job->session = session;
    job->slot = slot;
    job->output = output;
    job->bytes = bytes;
#ifdef OASIS_GAP92
    const unsigned previous = job->start;
#endif
    job->start = GetTickCount();
    job->pending = 1;
#ifdef OASIS_GAP92
    /* A gap of three output periods consumes most of the four-header
     * reserve. Yield only on this handoff. Never wait for a future AU. */
    const int sent = SetEvent(job->ready);
    if (sent && job->start - previous >= 60U) Sleep(0);
    return sent;
#elif defined(OASIS_PRIME92)
    const int sent = SetEvent(job->ready);
    if (sent && first) Sleep(0);
    return sent;
#elif defined(OASIS_YIELD89)
    /* Offer one scheduling opportunity after a successful handoff. The
     * owner still checks completion before any mixer or credit operation. */
    if(!SetEvent(job->ready))return 0;
    Sleep(0);
    return 1;
#else
    return SetEvent(job->ready);
#endif
}
#endif /* OASIS_INLINE90 */
