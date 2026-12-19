/* Script the CE dispatch and compare samples submitted to the sole WaveOut lease. */
#define I30_GUIDANCE_TRIAL 1
#define I30_FIELD_DIAGNOSTICS 1
#define exercise previous_exercise
#include "ce_audio_preemption.c"
#undef exercise

static unsigned step, opened, configured, media_acks, guide_acks, ended, invalid, bad_order;
static uint8_t media_frame[10 + I30_PLAYBACK_BYTES];
static uint8_t guide_frame[10 + 640];

static int send_wire(void *ctx, unsigned channel, unsigned flags, const uint8_t *data, unsigned length)
{
    (void)ctx;
    if (channel == 0 && length == 6 && data[1] == 19) return 1;
    if (channel == 0 && length == 2 && data[1] == 16) { ++ended; return 1; }
    if (channel != 4 && channel != 6) return 0;
    if (flags == CONTROL && length == 4 && data[1] == 8) { ++opened; return 1; }
    if (!flags && length == 9 && data[1] == 3) { ++configured; return 1; }
    if (!flags && length == 6 && data[1] == 4 && data[5] == 1) {
        if (channel == 4 && data[3] == 10) { ++media_acks; return 1; }
        if (channel == 6 && data[3] == 11) { ++guide_acks; return 1; }
    }
    return 0;
}

static int receive_wire(void *ctx, unsigned *channel, unsigned *flags, uint8_t **message,
                        I30ReadPoll poll, void *poll_context)
{
    static uint8_t focus[] = {0, 18, 8, 1};
    static uint8_t open_media[] = {0, 7, 8, 0, 16, 4};
    static uint8_t open_guide[] = {0, 7, 8, 0, 16, 6};
    static uint8_t setup[] = {0x80, 0, 8, 1};
    static uint8_t start_media[] = {0x80, 1, 8, 10, 16, 0};
    static uint8_t start_guide[] = {0x80, 1, 8, 11, 16, 0};
    static uint8_t stop[] = {0x80, 2};
    static uint8_t close[] = {0, 9};
    static uint8_t goodbye[] = {0, 15};
    (void)ctx;
    *flags = 0;
#define MESSAGE(ch, bytes) do { *channel = (ch); *message = (bytes); return sizeof(bytes); } while (0)
    switch (step++) {
    case 0: MESSAGE(0, focus);
    case 1: *flags = CONTROL; MESSAGE(4, open_media);
    case 2: MESSAGE(4, setup);
    case 3: MESSAGE(4, start_media);
    case 4: *flags = CONTROL; MESSAGE(6, open_guide);
    case 5: MESSAGE(6, setup);
    case 6: MESSAGE(6, start_guide);
    case 7: MESSAGE(4, media_frame);
    case 8:
        if (invalid) {
            *channel = 6;
            *message = guide_frame;
            return sizeof(guide_frame) - 1;
        }
        MESSAGE(6, guide_frame);
    case 9:
        if (!poll || playback_attempts || media_acks != 1 || guide_acks != 1) ++bad_order;
        now += 20U;
        if (!poll(poll_context) || playback_attempts != 1 || writes) ++bad_order;
        if (!poll(poll_context) || playback_attempts != 1) ++bad_order;
        ++now;
        if (!poll(poll_context) || playback_attempts != 2 || writes != 1) ++bad_order;
        MESSAGE(6, stop);
    case 10: MESSAGE(4, media_frame);
    case 11:
        now += 20U;
        if (!poll(poll_context) || writes != 2 || releases || acquires != 1) ++bad_order;
        *flags = CONTROL;
        MESSAGE(4, close);
    case 12: MESSAGE(6, start_guide);
    case 13: MESSAGE(6, guide_frame);
    case 14:
        now += 20U;
        if (!poll(poll_context) || writes != 3 || releases || guide_acks != 2) ++bad_order;
        *channel = 6;
        *message = guide_frame;
        return 12; /* One mono sample becomes three stereo frames. */
    case 15:
        now += 19U;
        if (!poll(poll_context) || writes != 3 || guide_acks != 3) ++bad_order;
        ++now;
        if (!poll(poll_context) || writes != 4 || releases) ++bad_order;
        MESSAGE(6, stop);
    default: MESSAGE(0, goodbye);
    }
#undef MESSAGE
}

static void fill(uint8_t *frame, unsigned size, unsigned sample)
{
    for (unsigned i = 10; i < size; i += 2) {
        frame[i] = (uint8_t)sample;
        frame[i + 1] = (uint8_t)(sample >> 8);
    }
}

static int expect_tail_samples(unsigned guide_frames)
{
    for (unsigned i = 0; i < I30_PLAYBACK_BYTES; i += 2U) {
        const unsigned sample = last_pcm[i] | ((unsigned)last_pcm[i + 1U] << 8);
        if (sample != (i < guide_frames * 4U ? 21000U : 20000U))
            return 0;
    }
    return 1;
}

static int split_guidance_tail_and_stop(const I30SecureChannel *wire)
{
    Projection v = {.wire = wire, .window = (CE_HANDLE)1, .audio_output = &device,
                    .audio_focused = 1, .usb_audio = 1, .playback = 1, .audio_state = STREAMING,
                    .guidance_state = STREAMING, .audio_session = 10, .guidance_session = 11};
    const unsigned before = writes;
    expected_pcm = 0;
    if (!start_shared_audio(&v, I30_MIX_MEDIA, 10) || !start_shared_audio(&v, I30_MIX_GUIDANCE, 11) ||
        !receive_shared_audio(&v, I30_MIX_MEDIA, 10, media_frame + 10, I30_PLAYBACK_BYTES) ||
        !receive_shared_audio(&v, I30_MIX_GUIDANCE, 11, guide_frame + 10, 2) ||
        !pump_shared_audio(&v) || writes != before) return 0;

    now += 12U;
    if (!receive_shared_audio(&v, I30_MIX_GUIDANCE, 11, guide_frame + 12, 2) ||
        !pump_shared_audio(&v) || writes != before) return 0;
    now += 7U;
    if (!pump_shared_audio(&v) || writes != before) return 0;
    ++now;
    busy_writes = 1;
    if (!pump_shared_audio(&v) || busy_writes || writes != before ||
        v.shared_audio->audio.queue.used[I30_MIX_GUIDANCE] != 24U) return 0;
    ++now;
    if (!pump_shared_audio(&v) || writes != before + 1U || !expect_tail_samples(6)) return 0;

    if (!receive_shared_audio(&v, I30_MIX_MEDIA, 10, media_frame + 10, I30_PLAYBACK_BYTES) ||
        !receive_shared_audio(&v, I30_MIX_GUIDANCE, 11, guide_frame + 10, 2) ||
        !pump_shared_audio(&v) || writes != before + 1U) return 0;
    stop_shared_audio(&v, 2U);
    now += 20U;
    if (!pump_shared_audio(&v) || writes != before + 2U || !expect_tail_samples(0) ||
        !v.audio_focused || v.audio_state != STREAMING || v.guidance_state != CONFIGURED) return 0;
    /* A stopped, solitary guidance tail cannot supply the next media deadline. */
    if (!start_shared_audio(&v, I30_MIX_GUIDANCE, 11)) return 0;
    v.guidance_state = STREAMING;
    if (!receive_shared_audio(&v, I30_MIX_GUIDANCE, 11, guide_frame + 10, 2) ||
        !pump_shared_audio(&v) || !v.shared_audio_due) return 0;
    stop_shared_audio(&v, 2U);
    now += 40U;
    if (!receive_shared_audio(&v, I30_MIX_MEDIA, 10, media_frame + 10, I30_PLAYBACK_BYTES) ||
        !pump_shared_audio(&v) || writes != before + 2U) return 0;
    now += 20U;
    if (!pump_shared_audio(&v) || writes != before + 3U || !expect_tail_samples(0)) return 0;
    release_audio(&v);
    LocalFree(v.shared_audio);
    return 1;
}

#ifdef OASIS_MEDIA_BURST
static uint8_t burst[8202];
static int pump_delayed(int guidance)
{
    I30SecureChannel wire = {.send = send_wire, .receive = receive_wire};
    Projection v = {.wire = &wire, .window = (CE_HANDLE)1, .audio_output = &device,
                    .audio_focused = 1, .usb_audio = 1, .playback = 1, .audio_state = STREAMING,
                    .audio_session = 10, .guidance_state = CONFIGURED};
    now = UINT32_MAX - 40U;
    if (!start_shared_audio(&v, 0, 10)) return 1;
    if (guidance) {
        if (!start_shared_audio(&v, 1, 11)) return 9;
        v.guidance_state = STREAMING;
        v.guidance_session = 11;
    }
    for (unsigned i = 0; i < 4; ++i)
        if (!audio_message(&v, 0, DATA, burst, sizeof(burst))) return 2;
    if (!pump_shared_audio(&v) || writes || media_acks) return 3;
    now += 200U;
    if (!pump_shared_audio(&v) || writes != 4 || media_acks != 1) return 4;
    if (!pump_shared_audio(&v) || writes != 4) return 5;
    if (guidance) {
        /* The fifth packet would have filled the old silent-prompt path
         * beyond capacity. Give the next output period to a real prompt. */
        if (!audio_message(&v, 0, DATA, burst, sizeof(burst)) ||
            !receive_shared_audio(&v, 1, 11, guide_frame + 10, 640)) return 10;
    }
    busy_writes = 1;
    now += 100U;
    if (!pump_shared_audio(&v) || writes != 4 || !v.busy_deadline) return 6;
    ++now;
    if (!pump_shared_audio(&v) || writes != 5 || v.busy_deadline) return 7;
    if (guidance && (bad_pcm || guide_acks != 1)) return 11;
    v.window = (CE_HANDLE)2;
    now += 240U;
    if (!pump_shared_audio(&v) || writes != 5 || v.audio_focused || v.audio_output ||
        v.shared_audio->pending[0] || v.shared_audio->audio.queue.used[0]) return 8;
    LocalFree(v.shared_audio);
    return 0;
}
#endif

int exercise(void)
{
    static const unsigned expected[] = {21000, 20000, 16000, 16000};
    expected_pcm = expected;
    short_pcm_index = 3;
    expected_pcm_count = sizeof(expected) / sizeof(expected[0]);
    fill(media_frame, sizeof(media_frame), 20000);
    fill(guide_frame, sizeof(guide_frame), 16000);
    I30SecureChannel wire = {.send = send_wire, .receive = receive_wire};
    busy_writes = 1;
    now = UINT32_MAX - 10U;
    if (!i30_projection_video(&wire, (CE_HANDLE)1, 0, 1, 0, 1, 0, &counters) ||
        opened != 2 || configured != 2 || media_acks != 2 || guide_acks != 3 ||
        ended != 1 || writes != 4 || playback_attempts != 5 || bad_pcm || bad_order ||
        acquires != 1 || releases != 1 || shared_audio_allocated ||
        trial_exit_reason != 2 || trial_exit_graceful != 1) return 1;

    step = 0;
    invalid = 1;
    if (i30_projection_video(&wire, (CE_HANDLE)1, 0, 1, 0, 1, 0, &counters) ||
        trial_exit_reason != 13 || trial_exit_graceful != 0 || media_acks != 3 ||
        guide_acks != 3 || ended != 1 || writes != 4 || shared_audio_allocated) return 2;

    Projection v = {.wire = &wire, .window = (CE_HANDLE)1, .audio_output = &device,
                    .audio_focused = 1, .usb_audio = 1, .playback = 1, .audio_state = STREAMING,
                    .guidance_state = STREAMING};
    uint8_t two_blocks[2 * I30_PLAYBACK_BYTES] = {0};
    if (!start_shared_audio(&v, I30_MIX_MEDIA, 10) || !start_shared_audio(&v, I30_MIX_GUIDANCE, 11) ||
        !receive_shared_audio(&v, I30_MIX_MEDIA, 10, two_blocks, sizeof(two_blocks)) ||
        !pump_shared_audio(&v) || !v.shared_audio->pending[I30_MIX_MEDIA] || media_acks != 3 ||
        !receive_shared_audio(&v, I30_MIX_GUIDANCE, 11, guide_frame + 10, 2)) return 3;
    v.window = (CE_HANDLE)2;
    now += 20U;
    unsigned before = releases;
    if (!yield_preempted_audio(&v) || !pump_shared_audio(&v) ||
        v.audio_focused || v.audio_output || v.audio_state != CONFIGURED ||
        v.guidance_state != CONFIGURED || v.shared_audio->pending[0] || v.shared_audio->pending[1] ||
        v.shared_audio->audio.queue.used[0] || v.shared_audio->audio.queue.used[1] ||
        media_acks != 3 || guide_acks != 3 || writes != 4 || releases != before + 1) return 4;
#ifdef OASIS_MEDIA_BURST
    static const uint8_t stop_music[] = {0x80, 2};
    if (v.revoked_inflight != 1U || audio_message(&v,0,DATA,media_frame,11) ||
        !audio_message(&v,0,DATA,media_frame,sizeof(media_frame)) ||
        !audio_message(&v,0,DATA,media_frame,sizeof(media_frame)) ||
        !audio_message(&v,0,STOP,stop_music,2)) return 9;
#endif
    if (v.revoked_inflight || audio_message(&v,0,DATA,media_frame,sizeof(media_frame))) return 6;
    v.window = (CE_HANDLE)1;
    v.audio_focused = 1;
    v.audio_output = &device;
    if (!start_shared_audio(&v,0,10) || !start_shared_audio(&v,1,11)) return 7;
    v.audio_state = v.guidance_state = STREAMING;
    v.window = (CE_HANDLE)2;
    if (!audio_message(&v,0,DATA,media_frame,sizeof(media_frame)) ||
#ifdef OASIS_MEDIA_BURST
        !audio_message(&v,0,DATA,media_frame,sizeof(media_frame)) ||
        !audio_message(&v,0,STOP,stop_music,2) ||
#else
        audio_message(&v,0,DATA,media_frame,sizeof(media_frame)) ||
#endif
        guidance_message(&v,0,DATA,guide_frame,11) ||
        !guidance_message(&v,0,DATA,guide_frame,sizeof(guide_frame)) ||
        guidance_message(&v,0,DATA,guide_frame,sizeof(guide_frame)) ||
        v.revoked_inflight || v.audio_output || v.audio_focused || releases!=before+2 ||
        media_acks!=3 || guide_acks!=3 || writes!=4) return 8;
    LocalFree(v.shared_audio);
    if (!split_guidance_tail_and_stop(&wire)) return 5;
#ifdef OASIS_MEDIA_BURST
    static const unsigned mixed[] = {20000,20000,20000,20000,21000};
    fill(burst, sizeof(burst), 20000);
    expected_pcm = 0;
    writes = media_acks = busy_writes = 0;
    if (pump_delayed(0)) return 12;
    expected_pcm = mixed;
    expected_pcm_count = 5;
    short_pcm_index = (unsigned)-1;
    writes = media_acks = guide_acks = busy_writes = bad_pcm = 0;
    return pump_delayed(1);
#else
    return 0;
#endif
}
