#define OASIS_A009 1
#define I30_GUIDANCE_TRIAL 1
#define I30_FIELD_DIAGNOSTICS 1
#define OASIS_MEDIA_BURST 1
#define OASIS_PLAYBACK_FOUR 1
#define OASIS_PROMPT_GAP 1
#define exercise original_exercise
#include "ce_audio_preemption.c"
#undef exercise

static int ack(void *ctx, unsigned ch, unsigned flags, const uint8_t *data, unsigned n)
{
    if (ch && data[1] == 4) ++acks;
    return 1;
}

int exercise(void)
{
#ifdef OASIS_MUSIC_HEAD
    static const unsigned samples[] = {20000, 21000, 21000};
#else
    static const unsigned samples[] = {21000, 21000, 21000};
#endif
    expected_pcm = samples;
    expected_pcm_count = 3;
    I30SecureChannel wire = {.send=ack};
    Projection v = {.wire=&wire,.window=(CE_HANDLE)1,.audio_output=&device,.audio_focused=1,
        .usb_audio=1,.playback=1,.audio_state=STREAMING,.audio_session=10,
        .guidance_state=STREAMING,.guidance_session=11,.diag=&counters};
    now=0xfffffff0U;
    if (!start_shared_audio(&v,0,10) || !start_shared_audio(&v,1,11)) return 1;
    if (!pump_shared_audio(&v) || playback_attempts) return 2;
    static uint8_t m[7680], g[1280];
    for (unsigned i=0;i<sizeof(m);i+=2) {m[i]=0x20; m[i+1]=0x4e;}
    for (unsigned i=0;i<sizeof(g);i+=2) {g[i]=0x80; g[i+1]=0x3e;}
    if (!receive_shared_audio(&v,0,10,m,sizeof(m)) || !receive_shared_audio(&v,1,11,g,sizeof(g))) return 3;
    busy_writes=1;
    if (!pump_shared_audio(&v) || writes || v.mixed_started || acks || playback_attempts!=1) return 4;
    if (!pump_shared_audio(&v) || playback_attempts!=1) return 5;
    ++now;
#ifdef OASIS_MUSIC_HEAD
    if (!pump_shared_audio(&v) || writes!=2 || acks!=1 || bad_pcm || !v.mixed_started) return 6;
    if (!receive_shared_audio(&v,0,10,m,3840)) return 7;
#else
    if (!pump_shared_audio(&v) || writes!=2 || acks!=2 || bad_pcm || !v.mixed_started) return 6;
    if (!receive_shared_audio(&v,0,10,m,3840) || !receive_shared_audio(&v,1,11,g,640)) return 7;
#endif
    now+=19;
    if (!pump_shared_audio(&v) || writes!=2) return 8;
    ++now;
    if (!pump_shared_audio(&v) || writes!=3 || bad_pcm) return 9;
#ifdef OASIS_MUSIC_HEAD
    if (acks!=3) return 13;
#else
    if (acks!=4) return 13;
#endif
    stop_shared_audio(&v,2);
    if (v.mixed_started || v.gap_end || !pump_shared_audio(&v) || writes!=3) return 10;
    v.window=(CE_HANDLE)2;
    if (!pump_shared_audio(&v) || v.gap_end || v.audio_output || writes!=3) return 11;
    return 0;
}
