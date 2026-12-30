/* A ready GDI blit can occupy the owner past the next WaveOut release.
 * Keep the done event untouched until the next ordinary poll. Do not wait,
 * move the cursor, grant a credit or change either clock. */
#if defined(I30_DEVICE_BUILD) || !defined(OASIS_SERIAL128) || !defined(OASIS_QUEUE132) || !defined(OASIS_PRIME125)
#error Private serial owner trial only
#endif
static int defer_present144(const Projection *v, uint32_t tick)
{
    const I30TrialChannels *c=v->shared_audio;
#if defined(OASIS_LOOK149) && !defined(OASIS_RECYCLE147)
#error Require an accepted recycled header
#endif
#ifndef OASIS_LOOK149
    if (!v->busy_deadline) return 0;
#endif
    if (v->close_pending || v->state!=STREAMING ||
        v->granted_focus!=PROJECTED || v->restore_focus || v->revoked_inflight ||
        !c || c->pending[1]!=1 || c->length[1]!=640 || c->offset[1]!=640 ||
        c->audio.resampler.phase || !draining_busy96(v,c)) return 0;
    const uint64_t now=v->shared_audio_time+(uint32_t)(tick-v->shared_audio_tick);
#ifdef OASIS_LOOK149
    /* A presentation can start within the last regular poll interval
     * before the pump sees the occupied header. No early audio retry. */
    if (!v->busy_deadline) {
        if (v->shared_audio_due<now || v->shared_audio_due-now>4U) return 0;
    } else
#endif
    /* Only the first period of the original 250 ms retry window. */
    if (v->busy_deadline<=now || v->busy_deadline-now>250U ||
        v->busy_deadline-now<=250U-SHARED_AUDIO_PERIOD_MS) return 0;
    const I30Playback *out=v->audio_output;
#ifdef OASIS_RECYCLE147
    /* Initial queue saturation alone is not evidence that playback is
     * moving. Allow ordinary presentation until a real resubmission. */
    if (!out->recycled) return 0;
#endif
    if (out->submitted_mask!=out->prepared) return 0;
    for (unsigned i=0;i<I30_PLAYBACK_SLOTS;++i) {
        const volatile WAVEHDR *slot=&out->slots[i];
        if ((slot->dwFlags&(WHDR_DONE|WHDR_INQUEUE|WHDR_PREPARED))!=
            (WHDR_INQUEUE|WHDR_PREPARED)) return 0;
    }
    return i30_projection_surface()==v->window;
}
