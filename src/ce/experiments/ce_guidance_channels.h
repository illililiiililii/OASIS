/* Isolated packet/credit model. This is not connected to the CE transport. */
#ifndef I30_GUIDANCE_CHANNELS_H
#define I30_GUIDANCE_CHANNELS_H
#include "ce_guidance_trial.h"

#define I30_TRIAL_PACKET_MAX 16384U
typedef struct {
    I30GuidanceTrial audio;
    uint8_t packet[2][I30_TRIAL_PACKET_MAX];
    size_t length[2], offset[2];
    unsigned pending[2], ack_failed;
} I30TrialChannels;

static void i30_trial_channels_init(I30TrialChannels *c)
{
    i30_trial_init(&c->audio);
    c->length[0] = c->length[1] = c->offset[0] = c->offset[1] = 0;
    c->pending[0] = c->pending[1] = c->ack_failed = 0;
}

static int i30_trial_channels_start(I30TrialChannels *c, unsigned stream, uint32_t session)
{
    if (!c || c->ack_failed || stream > 1U || c->pending[stream]) return -1;
    return i30_trial_start(&c->audio, stream, session);
}

static int i30_trial_channels_stop(I30TrialChannels *c, unsigned mask)
{
    if (!c || !mask || (mask & ~3U)) return -1;
    if (i30_trial_stop(&c->audio, mask)) return -1;
    for (unsigned i = 0; i < 2U; ++i)
        if (mask & (1U << i)) c->pending[i] = c->length[i] = c->offset[i] = 0;
    return 0;
}

/* Take a private copy before returning. No ACK here: pump acknowledges only
 * after every input byte is queued. The caller must not submit another packet
 * on this stream while its one credit is pending. Invalid input changes no
 * state. A session ID is a local state check, not a wire-level generation. */
static int i30_trial_channels_receive(I30TrialChannels *c, unsigned stream,
                                      uint32_t session, const uint8_t *pcm, size_t bytes)
{
    if (!c || c->ack_failed || c->audio.output_in_progress || stream > 1U || c->pending[stream] ||
        !c->audio.streaming[stream] || c->audio.session[stream] != session ||
        !pcm || !bytes || bytes > I30_TRIAL_PACKET_MAX ||
        (bytes & (stream == I30_MIX_MEDIA ? 3U : 1U))) return -1;
    for (size_t i = 0; i < bytes; ++i) c->packet[stream][i] = pcm[i];
    c->length[stream] = bytes;
    c->offset[stream] = 0;
    c->pending[stream] = 1;
    return 0;
}

/* ACK callback must return exactly 1 for success; all other values fail.
 * Return 1 after exactly one ACK, 0 while blocked, -1 on fatal error. A
 * failed send poisons this session: do not retry ambiguously transmitted ACKs.
 * This ACK means queued by the model, never driver completion or audibility. */
static int i30_trial_channels_pump(I30TrialChannels *c, unsigned stream,
                                   int (*ack)(void *, unsigned, uint32_t), void *ctx)
{
    size_t consumed = 0, remaining, space;
    int result;
    if (!c || !ack || c->ack_failed || stream > 1U || !c->pending[stream] ||
        !c->audio.streaming[stream] || c->audio.output_in_progress) return -1;
    remaining = c->length[stream] - c->offset[stream];
    space = I30_MIX_BLOCK_BYTES - c->audio.queue.used[stream];
    if (!space) return 0;
    if (stream == I30_MIX_MEDIA && remaining > space) remaining = space;
    if (!remaining && (stream == I30_MIX_MEDIA || !c->audio.resampler.phase)) return -1;
    result = i30_trial_push(&c->audio, stream, c->audio.session[stream],
                            c->packet[stream] + c->offset[stream], remaining, &consumed);
    if (result < 0) return -1;
    if (!result) return 0;
    c->offset[stream] += consumed;
    if (c->offset[stream] != c->length[stream] ||
        (stream == I30_MIX_GUIDANCE && c->audio.resampler.phase)) return 0;
    /* Reentrancy is forbidden for ACK as well as output callbacks. */
    c->audio.output_in_progress = 1;
    result = ack(ctx, stream, c->audio.session[stream]);
    c->audio.output_in_progress = 0;
    if (result != 1) { c->ack_failed = 1; c->audio.output_blocked = 1; return -1; }
    c->pending[stream] = c->length[stream] = c->offset[stream] = 0;
    return 1;
}

static int i30_trial_channels_render(I30TrialChannels *c,
                                      unsigned (*write)(void *, const uint8_t *, size_t), void *ctx)
{
    if (!c || c->ack_failed) return -1;
    return i30_trial_render(&c->audio, write, ctx);
}
#endif
