/* Exercise the real CE projection receive dispatch with a scripted wire. */
#define I30_GUIDANCE_TRIAL 1
#define I30_FIELD_DIAGNOSTICS 1
#define exercise previous_exercise
#include "ce_audio_preemption.c"
#undef exercise

static unsigned step, opened, configured, credited, ended, reject_data;
static uint8_t frame[650];
static int send_wire(void *ctx, unsigned channel, unsigned flags, const uint8_t *data, unsigned length)
{
    (void)ctx;
    if (channel == 0 && length == 6 && data[1] == 19) return 1;
    if (channel == 0 && length == 2 && data[1] == 16) { ++ended; return 1; }
    if (channel != 6) return 0;
    if (flags == CONTROL && length == 4 && data[1] == 8) { ++opened; return 1; }
    if (!flags && length == 9 && data[1] == 3) { ++configured; return 1; }
    if (!flags && length == 6 && data[1] == 4 && data[3] == 11 && data[5] == 1) { ++credited; return 1; }
    return 0;
}
static int receive_wire(void *ctx, unsigned *channel, unsigned *flags, uint8_t **message,
                        I30ReadPoll poll, void *poll_context)
{
    static uint8_t focus[] = {0, 18, 8, 1};
    static uint8_t open[] = {0, 7, 8, 0, 16, 6};
    static uint8_t setup[] = {0x80, 0, 8, 1};
    static uint8_t start[] = {0x80, 1, 8, 11, 16, 0};
    static uint8_t stop[] = {0x80, 2};
    static uint8_t close[] = {0, 9};
    static uint8_t goodbye[] = {0, 15};
    (void)ctx; (void)poll;
    if (reject_data && step == 4) ((Projection *)poll_context)->audio_state = STREAMING;
    *channel = step && step < 7 ? 6 : 0;
    *flags = step == 1 || step == 6 ? CONTROL : 0;
    switch (step++) {
    case 0: *message = focus; return sizeof(focus);
    case 1: *message = open; return sizeof(open);
    case 2: *message = setup; return sizeof(setup);
    case 3: *message = start; return sizeof(start);
    case 4: *message = frame; return sizeof(frame);
    case 5: *message = stop; return sizeof(stop);
    case 6: *message = close; return sizeof(close);
    default: *message = goodbye; return sizeof(goodbye);
    }
}
int exercise(void)
{
    I30SecureChannel wire = {.send = send_wire, .receive = receive_wire};
    if (!i30_projection_video(&wire, (CE_HANDLE)1, 0, 1, 0, 1, 0, 0) ||
        opened != 1 || configured != 1 || credited != 1 || ended != 1 || writes != 1 ||
        acquires != 1 || releases != 1 || trial_exit_reason != 2 || trial_exit_graceful != 1) return 1;
    step = 0; reject_data = 1; trial_exit_reason = trial_exit_graceful = 99;
    if (i30_projection_video(&wire, (CE_HANDLE)1, 0, 1, 0, 1, 0, &counters) ||
        trial_exit_reason != 13 || trial_exit_graceful != 0 || credited != 1 || ended != 1) return 8;
    acquires = releases = writes = 1;
    Projection v = {.wire = &wire, .window = (CE_HANDLE)1, .audio_output = &device,
                    .audio_focused = 1, .audio_state = CONFIGURED};
    const uint8_t open[] = {0, 7, 8, 0, 16, 6}, setup[] = {0x80, 0, 8, 1};
    const uint8_t start[] = {0x80, 1, 8, 11, 16, 0}, stop[] = {0x80, 2};
    if (guidance_message(&v, 0, DATA, frame, sizeof(frame)) ||
        !guidance_message(&v, CONTROL, OPEN, open, sizeof(open)) ||
        !guidance_message(&v, 0, SETUP, setup, sizeof(setup)) ||
        !guidance_message(&v, 0, START, start, sizeof(start))) return 2;
    v.audio_state = STREAMING;
    if (guidance_message(&v, 0, DATA, frame, sizeof(frame)) || credited != 1 || writes != 1) return 3;
    v.audio_state = CONFIGURED;
    v.window = (CE_HANDLE)2;
    if (guidance_message(&v, 0, DATA, frame, sizeof(frame)) || credited != 1 || writes != 1) return 4;
    v.window = (CE_HANDLE)1;
    busy_writes = 1;
    if (guidance_message(&v, 0, DATA, frame, sizeof(frame)) || credited != 1 || writes != 1) return 5;
    if (!guidance_message(&v, 0, STOP, stop, sizeof(stop)) || v.guidance_block ||
        v.audio_output != &device || releases != 1 ||
        !guidance_message(&v, 0, START, start, sizeof(start)) ||
        !guidance_message(&v, 0, DATA, frame, sizeof(frame)) || credited != 2 || writes != 2) return 6;
    release_audio(&v);
    if (v.guidance_block || v.guidance_used || v.guidance_state != CONFIGURED ||
        v.audio_focused || v.audio_output || releases != 2) return 7;
    return 0;
}
