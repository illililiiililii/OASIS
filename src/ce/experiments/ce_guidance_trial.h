/* Isolated single-thread trial. No CE, AAP or WaveOut integration.
 * The owner serializes all calls, including callbacks; callback re-entry is
 * rejected. An accepted output buffer cannot be recalled by a later STOP. */
#ifndef I30_GUIDANCE_TRIAL_H
#define I30_GUIDANCE_TRIAL_H
#include "ce_pcm_queue.h"
#include "ce_guidance_resample.h"

typedef struct {
    I30PcmQueue queue;
    I30GuidanceResampler resampler;
    uint32_t session[2];
    unsigned streaming[2], output_in_progress, output_blocked;
#ifndef OASIS_A009
    uint8_t converted[I30_MIX_BLOCK_BYTES];
#endif
    uint8_t output[I30_MIX_BLOCK_BYTES];
} I30GuidanceTrial;

static void i30_trial_init(I30GuidanceTrial *t)
{
    i30_pcm_init(&t->queue);
    i30_guidance_reset(&t->resampler);
    t->streaming[0] = t->streaming[1] = t->output_in_progress = t->output_blocked = 0;
    t->session[0] = t->session[1] = 0;
}

static int i30_trial_start(I30GuidanceTrial *t, unsigned stream, uint32_t session)
{
    if (!t || stream > 1U || t->output_in_progress || t->output_blocked || t->streaming[stream]) return -1;
    if (i30_pcm_stop(&t->queue, 1U << stream)) return -1;
    if (stream == I30_MIX_GUIDANCE) i30_guidance_reset(&t->resampler);
    t->session[stream] = session;
    t->streaming[stream] = 1;
    return 0;
}

static int i30_trial_stop(I30GuidanceTrial *t, unsigned mask)
{
    if (!t || !mask || (mask & ~3U) || t->output_in_progress) return -1;
    if (i30_pcm_stop(&t->queue, mask)) return -1;
    if (mask & 1U) t->streaming[0] = 0;
    if (mask & 2U) { t->streaming[1] = 0; i30_guidance_reset(&t->resampler); }
    return 0;
}

/* Consumed is set only on successful push. Return 0 for backpressure; no
 * pointer, converter state or queue changes on a rejected request. */
static int i30_trial_push(I30GuidanceTrial *t, unsigned stream, uint32_t session,
                          const uint8_t *data, size_t bytes, size_t *consumed)
{
    size_t in = 0, out = 0, space;
    I30GuidanceResampler next;
    int result;
    if (!consumed) return -1;
    *consumed = 0;
    if (!t || stream > 1U || t->output_in_progress || t->output_blocked || !t->streaming[stream] ||
        t->session[stream] != session || (bytes && !data) ||
        (!bytes && (stream == I30_MIX_MEDIA || !t->resampler.phase)) ||
        t->queue.used[stream] > I30_MIX_BLOCK_BYTES) return -1;
    space = I30_MIX_BLOCK_BYTES - t->queue.used[stream];
    if (stream == I30_MIX_MEDIA) {
        if (bytes & 3U) return -1;
        if (bytes > space) return 0;
        result = i30_pcm_push(&t->queue, stream, data, bytes);
        if (result == 1) *consumed = bytes;
        return result;
    }
    if (bytes & 1U) return -1;
    if (!space) return 0;
    next = t->resampler;
#ifdef OASIS_A009
    /* Publish only after conversion. No alias with the borrowed packet or
     * outstanding render ticket, and no second 3840-byte staging block. */
    if (t->queue.used[0] > I30_MIX_BLOCK_BYTES) return -1;
    if (t->queue.active) return 0;
    uint8_t *dst = t->queue.pcm[stream] + t->queue.used[stream];
    if (i30_guidance_convert(&next, data, bytes, dst, space, &in, &out)) return -1;
    if (!in && !out) return 0;
    t->queue.used[stream] += out;
    t->resampler = next;
    *consumed = in;
    return 1;
#else
    if (i30_guidance_convert(&next, data, bytes, t->converted, space, &in, &out)) return -1;
    if (!in && !out) return 0;
    result = i30_pcm_push(&t->queue, stream, t->converted, out);
    if (result == 1) { t->resampler = next; *consumed = in; }
    return result;
#endif
}

/* Callback returns 0 for accepted, 1 for busy, 2 for error. Buffer is only
 * valid during callback; the output implementation must own/copy it before
 * returning accepted. No OS-completion or speaker claim is made here. */
static int i30_trial_render(I30GuidanceTrial *t,
                            unsigned (*write)(void *, const uint8_t *, size_t), void *ctx)
{
    uint64_t ticket;
    unsigned result;
    int ready;
    if (!t || !write || t->output_in_progress || t->output_blocked) return -1;
    const uint8_t *payload = t->output;
#ifdef OASIS_MEDIA_BURST
    ready = i30_pcm_prepare_view(&t->queue, t->output, sizeof(t->output), &ticket, 0, &payload);
#else
    ready = i30_pcm_prepare(&t->queue, t->output, sizeof(t->output), &ticket);
#endif
    if (ready != 1) return ready;
    t->output_in_progress = 1;
    result = write(ctx, payload, sizeof(t->output));
    t->output_in_progress = 0;
    if (i30_pcm_finish(&t->queue, ticket, result == 0U)) return -1;
    return result == 0U ? 1 : result == 1U ? 0 : -1;
}
#endif
