/* Bounded packet and credit handling for the isolated CE guidance trial. */
#ifndef I30_GUIDANCE_CHANNELS_H
#define I30_GUIDANCE_CHANNELS_H
#include "ce_guidance_trial.h"

#define I30_TRIAL_PACKET_MAX 16384U
#if defined(OASIS_DEV49) || (defined(I30_DEVICE_BUILD) && defined(I30_USB_GUIDANCE))
/* Surface loss can occur between any two CE calls. Keep local cancellation
 * separate from a failed transport write and retire only outside callbacks. */
#define I30_SHARED_PREEMPT 1
#endif
#ifdef OASIS_PROMPT59
#if !defined(OASIS_COMPACT54) || !defined(OASIS_DEV48)
#error prompt ring requires the compact PC transport
#endif
#define PROMPT_DEPTH59 8U
#endif
#ifdef OASIS_COMPACT54
#if !defined(OASIS_LC50) || !defined(OASIS_DEV49) || !defined(OASIS_MEDIA_BURST)
#error compact ring requires PC dev49 AAC
#endif
#define MUSIC_DEPTH 8U
#else
#define MUSIC_DEPTH 4U
#endif
typedef struct {
    I30GuidanceTrial audio;
#ifdef OASIS_COMPACT54
    int16_t decoded[MUSIC_DEPTH][2048];
    uint8_t prompt[I30_TRIAL_PACKET_MAX];
#ifdef OASIS_PROMPT59
    uint16_t guide_size[PROMPT_DEPTH59];
    unsigned guide_head, guide_bytes, guide_pos;
#endif
#else
    uint8_t packet[2][I30_TRIAL_PACKET_MAX];
#endif
#ifdef OASIS_DEV48
    uint8_t **receiving;
    uint8_t *queued[5]; /* 0..3 music, 4 guidance, including AAP prefix */
#endif
    size_t length[2], offset[2];
    unsigned pending[2], ack_failed;
    uint64_t tail_deadline;
    unsigned tail_armed;
#ifdef OASIS_PC_IDLE191
    unsigned split_credit195;
#endif
#ifdef OASIS_MEDIA_BURST
    /* Head zero uses packet[MEDIA]. Keep guidance independent. */
#ifndef OASIS_COMPACT54
    uint8_t extra_media[3][I30_TRIAL_PACKET_MAX];
#endif
    size_t media_lengths[MUSIC_DEPTH];
    unsigned media_head;
#endif
} I30TrialChannels;

static void i30_trial_channels_init(I30TrialChannels *c)
{
    i30_trial_init(&c->audio);
#ifdef OASIS_PC_IDLE191
    c->split_credit195 = 0;
#endif
#ifdef OASIS_DEV48
    _Static_assert(I30_MIX_MEDIA==0 && I30_MIX_GUIDANCE==1,"channel indices");
    c->receiving=0;
#ifdef OASIS_COMPACT54
#ifdef OASIS_PROMPT59
    c->guide_head=c->guide_bytes=c->guide_pos=0;
    c->queued[4]=0;
#else
    c->queued[4]=c->prompt;
#endif
#else
    c->queued[0]=c->packet[0];
    for(unsigned i=1;i<4;i++)c->queued[i]=c->extra_media[i-1];
    c->queued[4]=c->packet[1];
#endif
#endif
#ifdef OASIS_MEDIA_BURST
    c->media_head = 0;
#endif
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
#ifdef OASIS_MEDIA_BURST
    if (mask & 1U) c->media_head = 0;
#endif
#ifdef OASIS_PROMPT59
    if (mask & 2U) c->guide_head=c->guide_bytes=c->guide_pos=0;
#endif
    if (mask & 2U) { c->tail_armed = 0; c->tail_deadline = 0; }
    return 0;
}

/* Obtain exclusive ownership before returning. No ACK here: pump acknowledges only
 * after every input byte of the head packet is queued. Some phones send a
 * burst even with one advertised credit. Never replace a pending payload.
 * A session ID is a local state check, not a wire-level generation. */
static int i30_trial_channels_receive(I30TrialChannels *c, unsigned stream,
                                      uint32_t session, const uint8_t *pcm, size_t bytes)
{
    if (!c || c->ack_failed || c->audio.output_in_progress || stream > 1U ||
        !c->audio.streaming[stream] || c->audio.session[stream] != session ||
        !pcm || !bytes || bytes > I30_TRIAL_PACKET_MAX ||
        (bytes & (stream == I30_MIX_MEDIA ? 3U : 1U))) return -1;
    unsigned slot = 0;
    unsigned capacity = 1U;
#ifdef OASIS_MEDIA_BURST
    if (stream == I30_MIX_MEDIA) {
        capacity = MUSIC_DEPTH;
        slot = (c->media_head + c->pending[stream]) % capacity;
    }
#endif
#ifdef OASIS_PROMPT59
    if (stream==I30_MIX_GUIDANCE) {
        /* Keep each authenticated message boundary until its own ACK.
         * The TLS receive slot never changes hands. The existing 16 KiB
         * allocation is enough for eight observed 2048-byte prompts. */
        if (!c->receiving || !c->receiving[stream] || pcm!=c->receiving[stream]+10 ||
            bytes>I30_TRIAL_PACKET_MAX-10 || bytes>sizeof(c->prompt)-c->guide_bytes ||
            c->pending[stream]>=PROMPT_DEPTH59) return -1;
        unsigned end=(c->guide_pos+c->guide_bytes)%sizeof(c->prompt);
        for (unsigned i=0; i<bytes; ++i) c->prompt[(end+i)%sizeof(c->prompt)]=pcm[i];
        c->guide_bytes+=bytes;
        c->guide_size[(c->guide_head+c->pending[stream])%PROMPT_DEPTH59]=(uint16_t)bytes;
        if (!c->pending[stream]) {
            c->length[stream]=bytes;
            c->offset[stream]=0;
        }
        ++c->pending[stream];
        return 0;
    }
#endif
    if (c->pending[stream] >= capacity) return -1;
#ifdef OASIS_DEV48
    /* The projection owner is also the only TLS reader. Transfer a complete
     * authenticated DATA packet, and give that reader the vacated slot.
     * No pointers change on fragments, capacity failure or rejected DATA. */
#ifdef OASIS_COMPACT54
    if (stream == I30_MIX_MEDIA) {
        if (bytes != sizeof(c->decoded[slot]) || pcm != (const uint8_t *)c->decoded[slot]) return -1;
        c->media_lengths[slot] = bytes;
    } else
#endif
    {
    unsigned index=stream==I30_MIX_MEDIA?slot:4;
    if(!c->receiving || !c->receiving[stream] || pcm!=c->receiving[stream]+10 ||
       bytes>I30_TRIAL_PACKET_MAX-10 || c->queued[index]==c->receiving[stream])return -1;
    uint8_t *spare=c->queued[index];
    c->queued[index]=c->receiving[stream];
    c->receiving[stream]=spare;
    if(stream==I30_MIX_MEDIA)c->media_lengths[slot]=bytes;
    }
#else
    uint8_t *dest = c->packet[stream];
#ifdef OASIS_MEDIA_BURST
    if (slot) {
        dest = c->extra_media[slot - 1U];
    }
    if (stream == I30_MIX_MEDIA) c->media_lengths[slot] = bytes;
#else
    (void)slot;
#endif
    for (size_t i = 0; i < bytes; ++i) dest[i] = pcm[i];
#endif
    if (!c->pending[stream]) {
        c->length[stream] = bytes;
        c->offset[stream] = 0;
    }
    ++c->pending[stream];
    return 0;
}

#ifdef I30_SHARED_PREEMPT
/* Only the local owner may cancel before any transport call. The caller must
 * immediately retire the queued generation, after leaving the callback. */
enum { I30_ACK_PREEMPTED = -2 };
#endif
#ifdef OASIS_COMMIT123
#if defined(I30_DEVICE_BUILD) || !defined(OASIS_EXTERNAL91) || !defined(OASIS_PROMPT59) || !defined(OASIS_PC_SW88)
#error Isolated external guidance fixture only
#endif
#endif
#if defined(OASIS_COMMIT123) || defined(OASIS_PC_IDLE191)
static int complete123(I30TrialChannels *,unsigned,int (*)(void *,unsigned,uint32_t),void *);
#ifdef OASIS_BOUNDARY151
/* The last 2 KiB packet of a five-packet run also ends exactly on a
 * mixer boundary. A partial block still needs the next peer packet. */
static int at_boundary151(const I30TrialChannels *c)
{
    return (c->length[1]==640U || c->length[1]==2048U) &&
           c->offset[1]==c->length[1] && !c->audio.resampler.phase;
}
#endif
#endif

#ifdef OASIS_PC_PACKET196
/* Only the split route, one fully converted packet and integral milliseconds.
 * Retain this packet until its last bytes have passed the normal sink. */
static int fragment196(const I30TrialChannels *c)
{
    const size_t bytes = c->audio.queue.used[1];
    return c->split_credit195 && !c->ack_failed && c->pending[1]==1U &&
        !c->pending[0] && !c->audio.queue.used[0] && c->audio.streaming[1] &&
        !c->audio.output_in_progress && !c->audio.output_blocked && !c->tail_armed &&
        c->length[1] && c->offset[1]==c->length[1] && !c->audio.resampler.phase &&
        bytes && bytes<I30_MIX_BLOCK_BYTES && !(bytes%192U);
}
#endif

/* ACK callback must return exactly 1 for success. Uncertain sends are fatal.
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
#ifdef OASIS_PC_PACKET196
    if (stream==I30_MIX_GUIDANCE && fragment196(c)) return 0;
#endif
    remaining = c->length[stream] - c->offset[stream];
    space = I30_MIX_BLOCK_BYTES - c->audio.queue.used[stream];
    if (!space) return 0;
    if (stream == I30_MIX_MEDIA && remaining > space) remaining = space;
    if (!remaining && (stream == I30_MIX_MEDIA || !c->audio.resampler.phase)) return -1;
#ifdef OASIS_DEV48
#ifdef OASIS_COMPACT54
#ifdef OASIS_PROMPT59
    const uint8_t *head=(const uint8_t *)c->decoded[c->media_head];
    if (stream==I30_MIX_GUIDANCE) {
        unsigned pos=(c->guide_pos+c->offset[stream])%sizeof(c->prompt);
        if (remaining>sizeof(c->prompt)-pos) remaining=sizeof(c->prompt)-pos;
        head=c->prompt+pos;
    }
#else
    const uint8_t *head = stream == I30_MIX_MEDIA ?
        (const uint8_t *)c->decoded[c->media_head] : c->queued[4]+10;
#endif
#else
    const uint8_t *head=c->queued[stream==I30_MIX_MEDIA?c->media_head:4]+10;
#endif
#else
    const uint8_t *head = c->packet[stream];
#ifdef OASIS_MEDIA_BURST
    if (stream == I30_MIX_MEDIA && c->media_head)
        head = c->extra_media[c->media_head - 1U];
#endif
#endif
#ifdef OASIS_PROMPT59
    if (stream==I30_MIX_MEDIA)
#endif
        head += c->offset[stream];
    result = i30_trial_push(&c->audio, stream, c->audio.session[stream],head,remaining,&consumed);
    if (result < 0) return -1;
    if (!result) return 0;
    c->offset[stream] += consumed;
    if (c->offset[stream] != c->length[stream] ||
        (stream == I30_MIX_GUIDANCE && c->audio.resampler.phase)) return 0;
#ifdef OASIS_PC_PACKET196
    if (stream==I30_MIX_GUIDANCE && fragment196(c)) return 0;
#endif
#if defined(OASIS_COMMIT123) || defined(OASIS_PC_IDLE191)
    /* A peer may send STOP as soon as its last credit arrives. Keep this
     * exact 20 ms packet at the head until WaveOut accepts the block.
     * The full mixer prevents another copy. STOP/CLOSE still discard it. */
    if (stream==I30_MIX_GUIDANCE &&
#ifdef OASIS_PC_IDLE191
        c->split_credit195 &&
#elif defined(OASIS_BOUNDARY151)
        at_boundary151(c) &&
#else
        c->length[1]==640U &&
#endif
        c->audio.queue.used[1]==I30_MIX_BLOCK_BYTES) return 0;
    return complete123(c,stream,ack,ctx);
}

static int complete123(I30TrialChannels *c,unsigned stream,
                       int (*ack)(void *,unsigned,uint32_t),void *ctx)
{
    int result;
#endif
    /* Reentrancy is forbidden for ACK as well as output callbacks. */
    c->audio.output_in_progress = 1;
    result = ack(ctx, stream, c->audio.session[stream]);
    c->audio.output_in_progress = 0;
#ifdef I30_SHARED_PREEMPT
    if (result == I30_ACK_PREEMPTED) return I30_ACK_PREEMPTED;
#endif
    if (result != 1) { c->ack_failed = 1; c->audio.output_blocked = 1; return -1; }
    c->offset[stream] = c->length[stream] = 0;
    --c->pending[stream];
#ifdef OASIS_PROMPT59
    if (stream==I30_MIX_GUIDANCE) {
        size_t n=c->guide_size[c->guide_head];
        c->guide_bytes-=n;
        c->guide_pos=(c->guide_pos+n)%sizeof(c->prompt);
        c->guide_head=(c->guide_head+1)%PROMPT_DEPTH59;
        if (c->pending[stream]) c->length[stream]=c->guide_size[c->guide_head];
    }
#endif
#ifdef OASIS_MEDIA_BURST
    if (stream == I30_MIX_MEDIA) {
        c->media_head = c->pending[stream] ? (c->media_head + 1U) % MUSIC_DEPTH : 0U;
        if (c->pending[stream]) c->length[stream] = c->media_lengths[c->media_head];
    }
#endif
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
