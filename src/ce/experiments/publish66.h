/* PC-only. Called on the TLS owner while an unrelated record is borrowed.
 * Never invoke poll_projection, receive_shared_audio, LC, WaveOut, focus,
 * UI or an ACK callback here. The next normal poll validates output rights. */
#if defined(I30_DEVICE_BUILD) || !defined(OASIS_WORK65) || !defined(OASIS_PUMP65)
#error PC AAC worker required
#endif
static int publish66(void *context)
{
    Projection *v = context;
    Decode65 *job = v->aac65;
    if (!job || !job->pending) return 1;
    I30TrialChannels *c = v->shared_audio;
    if (!c || !v->lc.active || v->audio_state != STREAMING ||
        !v->audio_focused || !v->audio_output || job->session != v->audio_session ||
        job->slot >= MUSIC_DEPTH || c->pending[0] >= MUSIC_DEPTH ||
        (c->media_head+c->pending[0])%MUSIC_DEPTH != job->slot ||
        job->output != c->decoded[job->slot]) return 0;
#ifndef OASIS_INLINE90
    unsigned state = WaitForSingleObject(job->done,0);
    if (state == 258U) return GetTickCount()-job->start < 250U;
    if (state) return 0;
#endif
    job->pending = 0;
    if (job->result != 4096 || i30_trial_channels_receive(c,I30_MIX_MEDIA,
        job->session,(const uint8_t *)job->output,4096)) return 0;
    o50(11,4,4096,GetTickCount()-job->start);
    o50(8,0,1,job->bytes);
    o50(84,4,job->slot,c->pending[0]);
    return 1;
}
