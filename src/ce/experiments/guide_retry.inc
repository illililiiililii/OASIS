/* Private A011 split build. A busy in-flight slot has no retry token.
 * A real driver refusal earns one service opportunity before this poll
 * hands control to the display, touch and USB routines.
 * Never loop or renew the original deadline. */
static int service_refused_guide(Projection *v)
{
    if (v->guide_refusal != 1U) return 1;
    v->guide_refusal = 2U;
    I30TrialChannels *c = v->shared_audio;
    I30Playback *out = v->audio_output;
    if (!v->external91 || !v->busy_deadline || !v->audio_focused ||
        !out || !out->handle || out->closing || out->reset_done ||
        !v->window || v->granted_focus != PROJECTED || v->output_preempted ||
        v->guidance_state != STREAMING || v->audio_state == STREAMING ||
        v->goodbye_sent || v->close_pending || !c || c->ack_failed ||
        c->audio.output_in_progress || c->audio.queue.active ||
        c->pending[0] || c->audio.queue.used[0] || !c->audio.queue.used[1] ||
        !c->audio.streaming[1] || c->audio.session[1] != v->guidance_session)
        return 1;
    if (i30_projection_surface() != v->window) return retire_preempted_audio(v);
    const uint32_t tick = v->shared_audio_tick;
    const uint64_t start = v->shared_audio_time;
    const uint64_t now = start + (uint32_t)(GetTickCount() - tick);
    if (now >= v->busy_deadline) return 1;
    if (now < v->shared_audio_due) {
        if (v->shared_audio_due != now + 1U || v->shared_audio_due >= v->busy_deadline)
            return 1;
        Sleep(1);
    }
    if (!yield_preempted_audio(v)) return 0;
    const uint64_t ready = start + (uint32_t)(GetTickCount() - tick);
    if (ready < v->shared_audio_due || ready >= v->busy_deadline ||
        !v->audio_focused || v->audio_output != out || v->shared_audio != c ||
        v->guide_refusal != 2U || v->close_pending || v->goodbye_sent)
        return 1;
    /* A camera may arrive between the post-yield ownership check and
     * the final surface read. Release here, before processing another
     * frame or replying to a pending video request. */
    if (i30_projection_surface() != v->window) return retire_preempted_audio(v);
#ifdef OASIS_GRACE19
    if (local_exit_pending(v)) return 1;
#endif
    return pump_shared_audio(v);
}
