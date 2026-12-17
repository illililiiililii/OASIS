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
    uint64_t tail_deadline;
    unsigned tail_armed;
} I30TrialChannels;

static void i30_trial_channels_init(I30TrialChannels *c)
{
    i30_trial_init(&c->audio);
    c->length[0] = c->length[1] = c->offset[0] = c->offset[1] = 0;
    c->pending[0] = c->pending[1] = c->ack_failed = 0;
    c->tail_deadline = 0;
    c->tail_armed = 0;
}

static int i30_trial_channels_start(I30TrialChannels *c, unsigned stream, uint32_t session)
{
    if (!c || c->ack_failed || stream > 1U || c->pending[stream]) return -1;
    if (i30_trial_start(&c->audio, stream, session)) return -1;
    if (stream == I30_MIX_GUIDANCE) { c->tail_armed = 0; c->tail_deadline = 0; }
    return 0;
}

static int i30_trial_channels_stop(I30TrialChannels *c, unsigned mask)
{
    if (!c || !mask || (mask & ~3U)) return -1;
    if (i30_trial_stop(&c->audio, mask)) return -1;
    for (unsigned i = 0; i < 2U; ++i)
        if (mask & (1U << i)) c->pending[i] = c->length[i] = c->offset[i] = 0;
    if (mask & 2U) { c->tail_armed = 0; c->tail_deadline = 0; }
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
    int result;
    unsigned guide_full;
    if (!c || c->ack_failed) return -1;
    guide_full = c->audio.queue.used[1] == I30_MIX_BLOCK_BYTES;
    result = i30_trial_render(&c->audio, write, ctx);
    if (result == 1 && guide_full) { c->tail_armed = 0; c->tail_deadline = 0; }
    return result;
}

/* Caller supplies one absolute monotonic deadline for the current session.
 * Cannot replace an armed deadline during backpressure. */
static int i30_trial_channels_arm_tail(I30TrialChannels *c, uint32_t session, uint64_t deadline)
{
    if (!c || c->ack_failed || c->audio.output_in_progress || c->tail_armed ||
        !c->audio.streaming[1] || c->audio.session[1] != session) return -1;
    c->tail_deadline = deadline;
    c->tail_armed = 1;
    return 0;
}

/* Optional research policy only. No timer or scheduling guarantee is implied. A partial
 * guidance block is zero-padded only after that deadline and only when no
 * part of its incoming packet is pending. A partial media block is retained.
 * Busy/error preserves the entire queue; accepted consumes selected streams.
 * Deadline is discarded on successful render, guidance STOP or session start. */
static int i30_trial_channels_render_tail(I30TrialChannels *c, uint64_t now,
                                          unsigned (*write)(void *, const uint8_t *, size_t), void *ctx)
{
    I30PcmQueue *q;
    uint64_t ticket;
    unsigned result;
    int ready;
    if (!c || !write || c->ack_failed || c->audio.output_in_progress || c->audio.output_blocked) return -1;
    q = &c->audio.queue;
    if (q->active || q->used[0] > I30_MIX_BLOCK_BYTES || q->used[1] > I30_MIX_BLOCK_BYTES ||
        (q->used[0] & 3U) || (q->used[1] & 3U)) return -1;
    if (!c->tail_armed || now < c->tail_deadline || !c->audio.streaming[1] || c->pending[1] ||
        !q->used[1] || q->used[1] >= I30_MIX_BLOCK_BYTES) return 0;
    ready = i30_pcm_prepare_mask(q, c->audio.output, sizeof(c->audio.output), &ticket, 2U);
    if (ready != 1) return ready;
    c->audio.output_in_progress = 1;
    result = write(ctx, c->audio.output, sizeof(c->audio.output));
    c->audio.output_in_progress = 0;
    if (i30_pcm_finish(q, ticket, result == 0U)) return -1;
    if (!result) { c->tail_armed = 0; c->tail_deadline = 0; }
    return result == 0U ? 1 : result == 1U ? 0 : -1;
}
#endif
