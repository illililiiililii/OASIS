/* Isolated PC-only pressure trial. Retain the current validated receive
 * slot, without accepting it or issuing credit. No extra receive or worker.
 * Unrelated video/control messages never enter this path. */
#if defined(I30_DEVICE_BUILD) || !defined(OASIS_CARRY93) || !defined(OASIS_GRACE19)
#error Flow trial needs PC prompt cadence and local-exit handling
#endif

#if defined(OASIS_BOTH97) && (!defined(OASIS_RETURNED96) || !defined(OASIS_DRAIN96))
#error Both-completion trial requires the guarded four-header path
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

#ifdef OASIS_RETURNED96
#if !defined(OASIS_AHEAD96) || defined(I30_DEVICE_BUILD) || !defined(OASIS_STAGE95)
#error Returned-header observation requires the checked PC guidance ring
#endif
/* A serial sink can return both older buffers during the same late wake.
 * A refusal on the still-owned mixer head consumes the ordinary poll. Spend
 * one of the remaining polls on that observed transition, at most once. */
static int returned_pair96(const Projection *v, const I30TrialChannels *c,
                           const WAVEHDR *head, uint64_t due, uint64_t deadline,
                           uint32_t tick)
{
    if (!head || v->waiting_header95 || v->priming95 || v->returned96 ||
        v->shared_audio_due!=v->shared_audio_time+1U || v->busy_deadline!=deadline ||
        prompt_header95(v,c)!=head || c->pending[1]!=PROMPT_DEPTH59 ||
        !pending_write95(v,c,tick) ||
        due>v->shared_audio_time+(uint32_t)(tick-v->shared_audio_tick) ||
        i30_projection_surface()!=v->window) return 0;
    for (unsigned i=0;i<I30_PLAYBACK_SLOTS;++i)
        if ((v->audio_output->slots[i].dwFlags&(WHDR_DONE|WHDR_PREPARED|WHDR_INQUEUE))!=
            (WHDR_DONE|WHDR_PREPARED)) return 0;
    return 1;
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
#ifdef OASIS_RETURNED96
    const WAVEHDR *head96=NULL;
    uint64_t due96=0,deadline96=0;
#ifdef OASIS_BOTH97
    unsigned consumed97=0;
#endif
#endif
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
#ifdef OASIS_RETURNED96
            /* Only arm from two queued predecessors and two free successors.
             * A refused prime must leave this exact cursor in place. */
            if (ahead96(v,c,v->shared_audio_time+(uint32_t)(start-v->shared_audio_tick)) &&
                (out->slots[(out->cursor+I30_PLAYBACK_SLOTS-2U)%I30_PLAYBACK_SLOTS].dwFlags&WHDR_INQUEUE)) {
                head96=&out->slots[out->cursor];
                due96=v->shared_audio_due;
            }
#endif
            v->priming95=1;
            int ok=service(v);
            v->priming95=0;
            if (!ok) return 0;
#ifdef OASIS_RETURNED96
            deadline96=v->busy_deadline;
            if (!deadline96) head96=NULL;
#endif
            continue;
        }
#endif
#ifdef OASIS_RETURNED96
        if (head96 && n>1 && returned_pair96(v,c,head96,due96,deadline96,GetTickCount())) {
            v->returned96=head96;
#ifdef OASIS_BOTH97
            /* Both predecessors changed from queued to done since the
             * rejected prime. Consume at most one poll per predecessor.
             * Re-enter all session, cursor, deadline and ownership checks
             * before using the second event. Never replenish on refusal. */
#ifdef OASIS_FLOW_FIXTURE94
            v->second_completion97=consumed97;
#endif
            if (++consumed97==2) head96=NULL;
#else
            head96=NULL;
#endif
            int ok=service(v);
#ifdef OASIS_BOTH97
            if (v->returned96) head96=NULL; /* pump never consumed the first notification */
#endif
            v->returned96=NULL;
#if defined(OASIS_BOTH97) && defined(OASIS_FLOW_FIXTURE94)
            v->second_completion97=0;
#endif
            if (!ok) return 0;
            continue;
        }
#endif
#ifdef OASIS_BOTH97
        if (consumed97) head96=NULL; /* never save a spare notification across a wait */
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

#ifdef OASIS_RETIRE100
#if defined(I30_DEVICE_BUILD) || !defined(OASIS_BOTH97) || !defined(OASIS_DRAIN96) || !defined(OASIS_FOCUS57)
#error PC external music guidance failure isolation only
#endif
/* A terminal DATA refusal is not a successful prompt. Retire only the failed
 * audio lease and send the standard permanent focus loss. Never acknowledge
 * this DATA, retry it under another lease or fabricate a focus grant. */
static int retire_pressure100(Projection *v,unsigned flags,unsigned code,
                              const uint8_t *message,unsigned size)
{
    I30TrialChannels *c=v->shared_audio;
    if (!message || !v->wire || !v->wire->send || !c || !c->receiving ||
        c->receiving[1]!=message || !v->waited95 || v->waiting_header95 ||
        v->priming95 || v->returned96 || v->close_pending || v->restore_focus ||
        v->revoked_inflight || v->media_grant || v->guidance_state!=STREAMING ||
        prompt_status92(v,flags,code,size)!=6 || !prompt_header95(v,c) ||
        c->pending[1]!=PROMPT_DEPTH59 || !pending_write95(v,c,GetTickCount()) ||
        i30_projection_surface()!=v->window)
        return 0;
#ifdef I30_PCM_BACKPRESSURE
    if (v->held_pcm) return 0;
#endif
    for (unsigned i=0;i<I30_PLAYBACK_SLOTS;++i)
        if ((v->audio_output->slots[i].dwFlags&(WHDR_DONE|WHDR_PREPARED|WHDR_INQUEUE))!=
            (WHDR_DONE|WHDR_PREPARED)) return 0;
    if (!lose_audio_focus(v) || v->close_pending || v->audio_output || v->audio_focused ||
        v->guidance_state!=CONFIGURED || v->shared_audio!=c || c->ack_failed ||
        c->pending[1] || c->guide_bytes || c->audio.queue.used[1] || v->busy_deadline)
        return 0;
    OutputDebugStringW(L"O100 guidance output unavailable.\r\n");
    return 1;
}
#endif
