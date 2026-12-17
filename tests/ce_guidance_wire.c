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

int exercise(void)
{
    static const unsigned expected[] = {0x7fff, 20000, 16000, 16000};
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
    LocalFree(v.shared_audio);
    return 0;
}
