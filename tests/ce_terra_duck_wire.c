/* Independent busy/retry and tail-boundary waveform check of CE projection. */
#define I30_GUIDANCE_TRIAL 1
#ifndef OASIS_JOIN_20
#define OASIS_MIX_WINDOW_TRIAL 1
#endif
#define I30_FIELD_DIAGNOSTICS 1
#define exercise previous_exercise
#include "ce_audio_preemption.c"
#undef exercise
#include "terra_duck_vectors.h"

static unsigned step, media_ack, guide_ack, ended, failed;
static uint8_t media_frame[10+3840], guide_frame[10+640];
static int send_wire(void *ctx, unsigned channel, unsigned flags, const uint8_t *data, unsigned size)
{
    (void)ctx;
    if (!channel && size==6 && data[1]==19) return 1;
    if (!channel && size==2 && data[1]==16) { ++ended; return 1; }
    if ((channel==4 || channel==6) && flags==CONTROL && size==4 && data[1]==8) return 1;
    if ((channel==4 || channel==6) && !flags && size==9 && data[1]==3) return 1;
    if (!flags && size==6 && data[1]==4 && data[5]==1) {
        if (channel==4 && data[3]==10) { ++media_ack; return 1; }
        if (channel==6 && data[3]==11) { ++guide_ack; return 1; }
    }
    return 0;
}
static void compare(const uint8_t *actual, const uint8_t *expected)
{
    if (!actual) { ++failed; return; }
    for (unsigned i=0;i<3840;++i) if (actual[i]!=expected[i]) { ++failed; return; }
}
static int receive_wire(void *ctx, unsigned *channel, unsigned *flags, uint8_t **msg,
                        I30ReadPoll poll, void *opaque)
{
    static uint8_t focus[]={0,18,8,1}, open4[]={0,7,8,0,16,4}, open6[]={0,7,8,0,16,6};
    static uint8_t setup[]={0x80,0,8,1}, start4[]={0x80,1,8,10,16,0};
    static uint8_t start6[]={0x80,1,8,11,16,0}, stop[]={0x80,2}, goodbye[]={0,15};
    (void)ctx; *flags=0;
#define MSG(ch,p) do { *channel=(ch); *msg=(p); return sizeof(p); } while (0)
    switch (step++) {
    case 0: MSG(0,focus);
    case 1: *flags=CONTROL; MSG(4,open4);
    case 2: MSG(4,setup);
    case 3: MSG(4,start4);
    case 4: *flags=CONTROL; MSG(6,open6);
    case 5: MSG(6,setup);
    case 6: MSG(6,start6);
    case 7: MSG(4,media_frame);
    case 8: MSG(6,guide_frame);
    case 9: {
        Projection *v=opaque;
        now+=20;
        if (!poll || !poll(opaque) || playback_attempts!=1 || writes) ++failed;
        compare(v->shared_audio->audio.output, expected_duck);
        ++now;
        if (!poll(opaque) || playback_attempts!=2 || writes!=1) ++failed;
        compare(last_pcm, expected_duck);
#ifdef OASIS_HOST_CAPTURE
        /* Unicorn test memory above the synthetic stack. */
        for (unsigned i=0; i<3840; ++i)
            ((volatile uint8_t *)0x10a000)[i]=last_pcm[i];
#endif
        MSG(4,media_frame);
    }
    case 10: *channel=6; *msg=guide_frame; return 12; /* one source sample */
    case 11: *channel=6; *msg=guide_frame; return 12; /* second packet, same sample */
    case 12:
        now+=20;
        if (!poll(opaque) || writes!=2) ++failed;
        compare(last_pcm, expected_tail);
        MSG(6,stop);
    case 13: MSG(4,media_frame);
    case 14:
        now+=20;
        if (!poll(opaque) || writes!=3) ++failed;
        compare(last_pcm, music_input);
        MSG(0,goodbye);
    default: return -1;
    }
#undef MSG
}
int exercise(void)
{
    for (unsigned i=0;i<3840;++i) media_frame[10+i]=music_input[i];
    for (unsigned i=0;i<640;++i) guide_frame[10+i]=guide_input[i];
    I30SecureChannel wire={.send=send_wire,.receive=receive_wire};
    busy_writes=1;
    if (!i30_projection_video(&wire,(CE_HANDLE)1,0,1,0,1,0,&counters) ||
        failed || writes!=3 || playback_attempts!=4 || media_ack!=3 || guide_ack!=3 ||
        ended!=1 || acquires!=1 || releases!=1 || shared_audio_allocated) return 1;
    /* A guide-only tail is stopped just before its deadline. A later media
       block gets its own deadline and must never inherit the old PCM/timer. */
    Projection v = {.wire=&wire,.window=(CE_HANDLE)1,.audio_output=&device,.audio_focused=1,
                    .usb_audio=1,.playback=1,.audio_state=CONFIGURED,.guidance_state=STREAMING,
                    .guidance_session=11,.diag=&counters};
    const uint8_t stop[]={0x80,2};
    if (!start_shared_audio(&v,I30_MIX_GUIDANCE,11) ||
        !receive_shared_audio(&v,I30_MIX_GUIDANCE,11,guide_frame+10,2) ||
        !pump_shared_audio(&v) || !v.shared_audio->tail_armed) return 2;
    now+=19;
    if (!pump_shared_audio(&v) || writes!=3 ||
        !guidance_message(&v,0,STOP,stop,sizeof(stop)) || v.shared_audio->tail_armed ||
        v.shared_audio_due || v.shared_audio->audio.queue.used[1]) return 3;
    v.audio_state=STREAMING; v.audio_session=10;
    if (!start_shared_audio(&v,I30_MIX_MEDIA,10) ||
        !receive_shared_audio(&v,I30_MIX_MEDIA,10,media_frame+10,3840) ||
        !pump_shared_audio(&v)) return 4;
    now+=19;
    if (!pump_shared_audio(&v) || writes!=3) return 5;
    ++now;
    if (!pump_shared_audio(&v) || writes!=4) return 6;
    compare(last_pcm,music_input);
    /* After an underrun, one overdue media packet must leave one bounded
       mixing window for the immediately following active guidance stream. */
    v.guidance_state=STREAMING;
    if (!start_shared_audio(&v,1,11)) return 12;
    now+=90;
    if (!receive_shared_audio(&v,0,10,media_frame+10,3840) ||
        !pump_shared_audio(&v) || writes!=4) return 13;
#ifdef OASIS_JOIN_20
    now+=45;
    if (!pump_shared_audio(&v) || writes!=4) return 22;
    if (!receive_shared_audio(&v,1,11,guide_frame+10,640) ||
        !pump_shared_audio(&v) || writes!=5) return 23;
#else
    now+=8;
    if (!receive_shared_audio(&v,1,11,guide_frame+10,640) ||
        !pump_shared_audio(&v) || writes!=4) return 14;
    now+=12;
    if (!pump_shared_audio(&v) || writes!=5) return 15;
#endif
    compare(last_pcm,expected_duck);
    now+=80;
    if (!receive_shared_audio(&v,0,10,media_frame+10,3840) ||
        !pump_shared_audio(&v) || writes!=5) return 16;
#ifdef OASIS_JOIN_20
    now+=59;
#else
    now+=19;
#endif
    if (!pump_shared_audio(&v) || writes!=5) return 17;
    ++now;
    if (!pump_shared_audio(&v) || writes!=6) return 18;
    compare(last_pcm,music_input);
#ifdef OASIS_JOIN_20
    if (!receive_shared_audio(&v,0,10,media_frame+10,3840) ||
        !pump_shared_audio(&v) || writes!=6) return 24;
    now+=20;
    if (!pump_shared_audio(&v) || writes!=7) return 25;
    compare(last_pcm,music_input);
#endif
    unsigned before_rear=writes;
    stop_shared_audio(&v,3);
    LocalFree(v.shared_audio);
    if (failed || shared_audio_allocated) return 7;
    Projection rear = {.wire=&wire,.window=(CE_HANDLE)1,.audio_output=&device,.audio_focused=1,
                       .usb_audio=1,.playback=1,.audio_state=STREAMING,.audio_session=10,
                       .guidance_state=STREAMING,.guidance_session=11,.diag=&counters};
    if (!start_shared_audio(&rear,0,10) || !start_shared_audio(&rear,1,11) ||
        !receive_shared_audio(&rear,0,10,media_frame+10,3840) ||
        !receive_shared_audio(&rear,1,11,guide_frame+10,640) || !pump_shared_audio(&rear)) return 8;
    rear.window=(CE_HANDLE)2;
    if (!yield_preempted_audio(&rear) || rear.audio_focused || rear.audio_output ||
        rear.shared_audio->audio.queue.used[0] || rear.shared_audio->audio.queue.used[1]) return 9;
    now+=30;
    if (!pump_shared_audio(&rear) || writes!=before_rear) return 10;
    LocalFree(rear.shared_audio);
    if (shared_audio_allocated) return 11;
    return 0;
}
