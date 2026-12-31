/* Isolated 20 ms mixer for the virtual CE guidance experiment.
 * One owner thread, caller-owned non-overlapping objects/buffers; external
 * synchronization and OS buffer lifetime remain the caller's responsibility.
 * Each stream holds at most one 48 kHz stereo S16LE block. Partial blocks
 * wait until full; a complete peer block may render while the partial waits.
 * prepare freezes pushes until finish or STOP. Failed/busy output uses
 * finish(accepted=0), which leaves both PCM queues intact. STOP invalidates
 * the outstanding ticket; an already accepted OS buffer cannot be recalled.
 * Sum saturates to signed 16-bit. Optional media attenuation follows queued
 * guidance frames, including zero samples and excluding padding.
 */
#ifndef I30_CE_PCM_QUEUE_H
#define I30_CE_PCM_QUEUE_H
#include <stddef.h>
#include <stdint.h>

#define I30_MIX_BLOCK_BYTES 3840U
#define I30_MIX_MEDIA 0U
#define I30_MIX_GUIDANCE 1U

typedef struct {
    uint8_t pcm[2][I30_MIX_BLOCK_BYTES];
    size_t used[2];
    uint64_t generation;
    unsigned active, selected, attenuate_media;
} I30PcmQueue;

/* Only for a fresh object with no outstanding tickets. Use stop(mask=3)
 * between sessions; reinitializing an object can reuse old ticket numbers. */
static void i30_pcm_init(I30PcmQueue *q)
{
    q->used[0] = q->used[1] = 0;
    q->generation = 0;
    q->active = q->selected = q->attenuate_media = 0;
}

/* Return 1 on success, 0 on backpressure, -1 for invalid input. No partial
 * push: ownership stays with the caller if a block does not fit. */
static int i30_pcm_push(I30PcmQueue *q, unsigned stream, const uint8_t *data, size_t bytes)
{
    if (!q || stream > 1U || (bytes && !data) || (bytes & 3U) ||
        q->used[0] > I30_MIX_BLOCK_BYTES || q->used[1] > I30_MIX_BLOCK_BYTES)
        return -1;
    if (q->active || bytes > I30_MIX_BLOCK_BYTES - q->used[stream])
        return 0;
    for (size_t i = 0; i < bytes; ++i)
        q->pcm[stream][q->used[stream] + i] = data[i];
    q->used[stream] += bytes;
    return 1;
}

/* STOP of either stream, or both on global preemption, invalidates an
 * outstanding ticket without clearing the other stream. */
static int i30_pcm_stop(I30PcmQueue *q, unsigned mask)
{
    if (!q || !mask || (mask & ~3U))
        return -1;
    if (mask & 1U) q->used[0] = 0;
    if (mask & 2U) q->used[1] = 0;
    q->active = q->selected = 0;
    return 0;
}

/* The caller validates the queue and the selected streams before issuing.
 * Reject stale ownership and generation exhaustion for both output shapes. */
static inline int i30_pcm_claim(I30PcmQueue *q, unsigned selected, uint64_t *ticket)
{
    if (q->active || q->generation == UINT64_MAX)
        return -1;
    q->selected = selected;
    q->active = 1;
    *ticket = ++q->generation;
    return 1;
}

/* Exact-length, synchronous, unmixed stereo guidance only. A padded tail,
 * shared mix or caller that retains the pointer must use the normal path.
 * No queue mutation is allowed during the borrow. STOP cancels the ticket. */
static inline int i30_pcm_borrow_guide(I30PcmQueue *q, uint64_t *ticket,
                                       const uint8_t **payload, size_t *bytes)
{
    if (!q || !ticket || !payload || !bytes || q->used[I30_MIX_MEDIA] ||
        !q->used[I30_MIX_GUIDANCE] || q->used[I30_MIX_GUIDANCE] >= I30_MIX_BLOCK_BYTES ||
        q->used[I30_MIX_GUIDANCE] % 192U || i30_pcm_claim(q, 2U, ticket) != 1)
        return -1;
    *payload = q->pcm[I30_MIX_GUIDANCE];
    *bytes = q->used[I30_MIX_GUIDANCE];
    return 1;
}

/* Return 1 with a complete block and ticket, 0 if no full block is ready,
 * -1 for invalid input or while another ticket is outstanding. The generation
 * never wraps: exhaustion is an error rather than a stale-ticket collision. */
#ifdef OASIS_REVERSE_LEVEL
static int i30_pcm_prepare_level(I30PcmQueue *q, uint8_t *output, size_t capacity,
                                 uint64_t *ticket, unsigned partial_mask, const uint8_t **view,
                                 unsigned music_percent)
#else
static int i30_pcm_prepare_view(I30PcmQueue *q, uint8_t *output, size_t capacity,
                                uint64_t *ticket, unsigned partial_mask, const uint8_t **view)
#endif
{
    unsigned selected;
#ifdef OASIS_REVERSE_LEVEL
    if (music_percent > 100U) return -1;
#endif
    if (!q || !output || !ticket || capacity < I30_MIX_BLOCK_BYTES || q->active ||
        (partial_mask & ~2U) || (q->used[0] & 3U) || (q->used[1] & 3U) ||
        q->used[0] > I30_MIX_BLOCK_BYTES || q->used[1] > I30_MIX_BLOCK_BYTES)
        return -1;
    selected = (q->used[0] == I30_MIX_BLOCK_BYTES ? 1U : 0U) |
               (q->used[1] == I30_MIX_BLOCK_BYTES ||
                ((partial_mask & 2U) && q->used[1]) ? 2U : 0U);
    if (!selected)
        return 0;
    if (q->generation == UINT64_MAX)
        return -1;
    /* A whole unaccompanied stereo block already has the WaveOut format.
     * Only a synchronous consumer may borrow it, until finish or STOP.
     * A partial guidance tail selected by the deadline still needs mixing. */
    const uint8_t *borrowed = NULL;
    if (view) {
#ifdef OASIS_REVERSE_LEVEL
        if (selected == 1U && music_percent == 100U)
#else
        if (selected == 1U)
#endif
            borrowed = q->pcm[I30_MIX_MEDIA];
        else if (selected == 2U && q->used[I30_MIX_GUIDANCE] == I30_MIX_BLOCK_BYTES)
            borrowed = q->pcm[I30_MIX_GUIDANCE];
        *view = borrowed ? borrowed : output;
    }
    if (!borrowed) {
        for (size_t i = 0; i < I30_MIX_BLOCK_BYTES; i += 2U) {
            int32_t sum = 0;
            for (unsigned s = 0; s < 2U; ++s) {
                if ((selected & (1U << s)) && i < q->used[s]) {
                    uint32_t raw = (uint32_t)q->pcm[s][i] | ((uint32_t)q->pcm[s][i + 1U] << 8);
                    int32_t sample = raw < 0x8000U ? (int32_t)raw : (int32_t)raw - 65536;
                    if (s == I30_MIX_MEDIA && q->attenuate_media && (selected & 2U) &&
                        i < q->used[I30_MIX_GUIDANCE])
                        sample = sample / 4; /* Signed integer rounding toward zero. */
#ifdef OASIS_REVERSE_LEVEL
                    /* Scale only the isolated music sample. A rejected device
                     * write can retry against a newer policy and the same input. */
                    if (s == I30_MIX_MEDIA && music_percent < 100U)
                        sample = sample * (int32_t)music_percent / 100;
#endif
                    sum += sample;
                }
            }
            if (sum > 32767) sum = 32767;
            if (sum < -32768) sum = -32768;
            uint16_t value = (uint16_t)sum;
            output[i] = (uint8_t)value;
            output[i + 1U] = (uint8_t)(value >> 8);
        }
    }
    return i30_pcm_claim(q, selected, ticket);
}

#ifdef OASIS_REVERSE_LEVEL
static inline int i30_pcm_prepare_view(I30PcmQueue *q, uint8_t *output, size_t capacity,
                                        uint64_t *ticket, unsigned partial_mask, const uint8_t **view)
{
    return i30_pcm_prepare_level(q,output,capacity,ticket,partial_mask,view,100U);
}
#endif

static inline int i30_pcm_prepare_mask(I30PcmQueue *q, uint8_t *output, size_t capacity,
                                       uint64_t *ticket, unsigned partial_mask)
{
    return i30_pcm_prepare_view(q, output, capacity, ticket, partial_mask, NULL);
}

static inline int i30_pcm_prepare(I30PcmQueue *q, uint8_t *output, size_t capacity, uint64_t *ticket)
{
    return i30_pcm_prepare_mask(q, output, capacity, ticket, 0);
}

/* A matching accepted ticket consumes selected whole blocks once. Busy/error
 * rejects without consumption. Invalid/stale/duplicate tickets change nothing. */
static int i30_pcm_finish(I30PcmQueue *q, uint64_t ticket, unsigned accepted)
{
    if (!q || accepted > 1U || !q->active || ticket != q->generation)
        return -1;
    if (accepted) {
        if (q->selected & 1U) q->used[0] = 0;
        if (q->selected & 2U) q->used[1] = 0;
    }
    q->active = q->selected = 0;
    return 0;
}
#endif
