static int drained_media(const Projection *v,const I30TrialChannels *c)
{
    const I30Playback *out = v->audio_output;
    if (v->external91 || !v->usb_audio || v->shared_audio_due || !v->window ||
        !v->audio_focused || v->output_preempted || v->goodbye_sent || v->close_pending ||
        v->busy_deadline || !v->media_grant || v->audio_state!=STREAMING ||
        v->guidance_state==STREAMING || v->revoked_inflight || c->pending[1] ||
        c->audio.streaming[1] || c->audio.queue.used[1] || c->tail_armed ||
        !c->audio.streaming[0] || c->audio.session[0]!=v->audio_session ||
        c->audio.queue.used[0]!=I30_MIX_BLOCK_BYTES || c->ack_failed ||
        c->audio.output_in_progress || c->audio.output_blocked || c->audio.queue.active ||
        !out || !out->handle || out->closing || out->reset_done || !out->submitted_mask ||
        out->prepared!=(1U<<I30_SLOT_COUNT(out))-1U) return 0;
    for (unsigned i=0;i<I30_SLOT_COUNT(out);++i) {
        const volatile WAVEHDR *h=&out->slots[i];
        DWORD flags=h->dwFlags;
        if ((flags & (WHDR_PREPARED | WHDR_INQUEUE)) != WHDR_PREPARED ||
            ((out->submitted_mask & (1U<<i)) && !(flags & WHDR_DONE))) return 0;
    }
    return i30_projection_surface()==v->window;
}
