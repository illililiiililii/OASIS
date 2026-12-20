/* No idle write before a real pair, over pending data, past STOP or on rear. */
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
    static const unsigned samples[] = {21000, 0, 0};
    expected_pcm = samples;
    expected_pcm_count = 3;
    I30SecureChannel wire = {.send=ack};
    Projection v = {.wire=&wire,.window=(CE_HANDLE)1,.audio_output=&device,.audio_focused=1,
        .usb_audio=1,.playback=1,.audio_state=STREAMING,.audio_session=10,
        .guidance_state=STREAMING,.guidance_session=11,.diag=&counters};
    now=0xfffffff0U;
    if (!start_shared_audio(&v,0,10) || !start_shared_audio(&v,1,11)) return 1;
    if (!pump_shared_audio(&v) || playback_attempts) return 2;
    static uint8_t m[3840], g[640];
    for (unsigned i=0;i<sizeof(m);i+=2) {m[i]=0x20; m[i+1]=0x4e;}
    for (unsigned i=0;i<sizeof(g);i+=2) {g[i]=0x80; g[i+1]=0x3e;}
    if (!receive_shared_audio(&v,0,10,m,sizeof(m)) || !receive_shared_audio(&v,1,11,g,sizeof(g))) return 3;
    if (!pump_shared_audio(&v) || writes) return 4;
    now+=20;
    if (!pump_shared_audio(&v) || writes!=1 || acks!=2 || bad_pcm) return 5;
    now+=19;
    if (!pump_shared_audio(&v) || writes!=1) return 6;
    device.slots[3].dwFlags=WHDR_INQUEUE;
    ++now;
    if (!pump_shared_audio(&v) || writes!=1) return 7;
    device.slots[3].dwFlags=0;
    busy_writes=1;
    if (!pump_shared_audio(&v) || !pump_shared_audio(&v) || playback_attempts!=2) return 8;
    now+=20;
    if (!pump_shared_audio(&v) || writes!=2 || bad_pcm || acks!=2) return 9;
    now+=359;
    if (!pump_shared_audio(&v) || writes!=3 || bad_pcm || acks!=2) return 10;
    now+=20;
    if (!pump_shared_audio(&v) || writes!=3 || playback_attempts!=4) return 11;
    v.gap_end=v.shared_audio_time+200;
    stop_shared_audio(&v,2);
    if (v.gap_end || !pump_shared_audio(&v) || writes!=3) return 12;
    v.gap_end=v.shared_audio_time+200;
    v.window=(CE_HANDLE)2;
    if (!pump_shared_audio(&v) || v.gap_end || v.audio_output || writes!=3) return 13;
    return 0;
}
