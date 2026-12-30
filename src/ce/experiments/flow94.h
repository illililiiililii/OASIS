/* Isolated PC-only pressure trial. Retain the current validated receive
 * slot, without accepting it or issuing credit. No extra receive or worker.
 * Unrelated video/control messages never enter this path. */
#if defined(I30_DEVICE_BUILD) || !defined(OASIS_CARRY93) || !defined(OASIS_GRACE19)
#error Flow trial needs PC prompt cadence and local-exit handling
#endif

#ifdef OASIS_READY95
#ifndef OASIS_RETRY94
#error PC prompt readiness trial needs bounded WaveOut retry
#endif
static CE_WCHAR pressure95(const Projection *v)
{
    const I30TrialChannels *c=v->shared_audio; /* status 6 only */
    if (c->tail_armed) return L'T';
    if (!prompt_path92(v,c)) return L'M';
    if (!v->waited95) return v->busy_deadline ? L'B' : L'N';
#ifdef OASIS_RING95
    if (v->busy_deadline && v->waiting_header95) return L'H';
#endif
    if (v->busy_deadline) return L'W';
    return c->pending[1]>=PROMPT_DEPTH59 ? L'Q' : L'C';
}

static int pending_write95(const Projection *v, const I30TrialChannels *c, uint32_t tick)
{
    /* Only the existing WaveOut head can be retried by poll_projection.
     * Never renew its original deadline or enter on a partial mixer. */
    uint64_t clock = v->shared_audio_time + (uint32_t)(tick-v->shared_audio_tick);
    return v->busy_deadline>clock && c->pending[1] &&
           c->audio.queue.used[1]==I30_MIX_BLOCK_BYTES && !v->output_preempted;
}
#endif

static int room94(Projection *v, unsigned flags, unsigned code,
                  const uint8_t *msg, unsigned size, I30ReadPoll service)
{
#ifdef OASIS_READY95
    v->waited95=0;
#endif
    if (!service || !msg || !v->window || !v->external91 ||
        prompt_status92(v,flags,code,size)!=6) return 1;
    I30TrialChannels *c=v->shared_audio;
    I30Playback *out=v->audio_output;
    const uint32_t session=v->guidance_session;
    CE_HANDLE window=v->window;
    uint32_t start=GetTickCount();
    /* A 1024-sample prompt crosses up to four 320-sample mixer periods.
     * One final 4 ms poll can move the head into the newly freed slot. */
    for (unsigned n=0;n<21;++n) {
        if (v->goodbye_sent || !v->audio_focused || v->audio_output!=out ||
            v->shared_audio!=c || v->guidance_session!=session || v->window!=window ||
            !c->receiving || c->receiving[1]!=msg) return 0;
#ifdef OASIS_READY95
        if (!prompt_path92(v,c) ||
            (!n && v->busy_deadline && !pending_write95(v,c,start))) return 1;
#elif defined(OASIS_RETRY94)
        /* A transient WaveOut rejection inside this wait must not turn
         * into a USB receive failure. Do not enter on a pre-existing busy
         * slot. Only poll_projection may retry the original WaveOut head,
         * subject to its existing owner, deadline and preemption rules. */
        if (!prompt_path92(v,c) || (!n && v->busy_deadline)) return 1;
#else
        if (!prompt_only92(v,c)) return 1;
#endif
        if (prompt_status92(v,flags,code,size)!=6 ||
            i30_projection_surface()!=window) return 1;
        if ((uint32_t)(GetTickCount()-start)>=84U) break;
#ifdef OASIS_READY95
        v->waited95=1;
#endif
#ifdef OASIS_PRIME95
        /* A completed output header is available now. Spend one of the
         * same 21 service opportunities before the first scheduler wait.
         * The pump rechecks the live header and presentation owner. */
        if (!n && prime_prompt96(v,c,v->shared_audio_time+(uint32_t)(start-v->shared_audio_tick))) {
            v->priming95=1;
            int ok=service(v);
            v->priming95=0;
            if (!ok) return 0;
            continue;
        }
#endif
        Sleep(4);
        if (!service(v)) return 0;
    }
    /* The caller still has to submit through the original admission gate.
     * An expired wait is never a credit, slot release or capacity override. */
    return !v->goodbye_sent && v->window==window && v->guidance_session==session &&
        v->audio_focused && v->audio_output==out && v->shared_audio==c &&
        c->receiving && c->receiving[1]==msg;
}
