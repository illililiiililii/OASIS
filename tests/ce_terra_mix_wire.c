/* Independent waveform fixture for Sol's CE projection dispatch. */
#define I30_GUIDANCE_TRIAL 1
#define I30_FIELD_DIAGNOSTICS 1
#define exercise previous_exercise
#include "ce_audio_preemption.c"
#undef exercise
#include "terra_pcm_vectors.h"

static unsigned step, media_ack, guide_ack, ended, failed;
static uint8_t media_frame[10 + 3840], guide_frame[10 + 640];
static int send_wire(void *ctx, unsigned channel, unsigned flags, const uint8_t *data, unsigned size)
{
    (void)ctx;
    if (!channel && size == 6 && data[1] == 19) return 1;
    if (!channel && size == 2 && data[1] == 16) { ++ended; return 1; }
    if ((channel == 4 || channel == 6) && flags == CONTROL && size == 4 && data[1] == 8) return 1;
    if ((channel == 4 || channel == 6) && !flags && size == 9 && data[1] == 3) return 1;
    if (!flags && size == 6 && data[1] == 4 && data[5] == 1) {
        if (channel == 4 && data[3] == 10) { ++media_ack; return 1; }
        if (channel == 6 && data[3] == 11) { ++guide_ack; return 1; }
    }
    return 0;
}
static int receive_wire(void *ctx, unsigned *channel, unsigned *flags, uint8_t **msg,
                        I30ReadPoll poll, void *opaque)
{
    static uint8_t focus[] = {0,18,8,1}, open4[] = {0,7,8,0,16,4}, open6[] = {0,7,8,0,16,6};
    static uint8_t setup[] = {0x80,0,8,1}, start4[] = {0x80,1,8,10,16,0};
    static uint8_t start6[] = {0x80,1,8,11,16,0}, goodbye[] = {0,15};
    (void)ctx; *flags = 0;
#define MSG(ch, p) do { *channel=(ch); *msg=(p); return sizeof(p); } while (0)
    switch (step++) {
    case 0: MSG(0, focus);
    case 1: *flags=CONTROL; MSG(4, open4);
    case 2: MSG(4, setup);
    case 3: MSG(4, start4);
    case 4: *flags=CONTROL; MSG(6, open6);
    case 5: MSG(6, setup);
    case 6: MSG(6, start6);
    case 7: MSG(4, media_frame);
    case 8: MSG(6, guide_frame);
    case 9:
        now += 20;
        if (!poll || !poll(opaque) || writes != 1 || media_ack != 1 || guide_ack != 1) ++failed;
        for (unsigned i=0; i<3840; ++i) if (last_pcm[i] != expected_mixed[i]) { ++failed; break; }
        MSG(4, media_frame);
    case 10: MSG(6, guide_frame);
    case 11: {
        Projection *v = opaque;
        v->window = (CE_HANDLE)2;
        if (!yield_preempted_audio(v) || v->audio_focused || v->audio_output ||
            v->shared_audio->audio.queue.used[0] || v->shared_audio->audio.queue.used[1]) ++failed;
        now += 30;
        if (!pump_shared_audio(v) || writes != 1) ++failed;
        v->window = (CE_HANDLE)1;
        MSG(0, focus);
    }
    case 12: MSG(4, start4);
    case 13: MSG(6, start6);
    case 14:
        for (unsigned i=10;i<sizeof(media_frame);++i) media_frame[i]=0;
        for (unsigned i=10;i<sizeof(guide_frame);++i) guide_frame[i]=0;
        MSG(4, media_frame);
    case 15: MSG(6, guide_frame);
    case 16:
        now += 20;
        if (!poll(opaque) || writes != 2) ++failed;
        for (unsigned i=0;i<3840;++i) if (last_pcm[i]) { ++failed; break; }
        MSG(0, goodbye);
    default: return -1;
    }
#undef MSG
}
int exercise(void)
{
    for (unsigned i=0;i<3840;++i) media_frame[10+i]=music_input[i];
    for (unsigned i=0;i<640;++i) guide_frame[10+i]=guide_input[i];
    I30SecureChannel wire = {.send=send_wire, .receive=receive_wire};
    if (!i30_projection_video(&wire, (CE_HANDLE)1, 0, 1, 0, 1, 0, &counters) ||
        failed || writes != 2 || ended != 1 || shared_audio_allocated ||
        media_ack != 3 || guide_ack != 3 || acquires != 2 || releases != 2) return 1;
    return 0;
}
