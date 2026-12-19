/* ARM projection audio, one outstanding packet per stream. */
#define I30_GUIDANCE_TRIAL 1
#define OASIS_JOIN_20 1
#define I30_FIELD_DIAGNOSTICS 1
#define exercise previous_exercise
#include "ce_audio_preemption.c"
#undef exercise
#ifndef OASIS_AUDIO_ROUNDS
#define OASIS_AUDIO_ROUNDS 600U
#endif
static unsigned credits[2];
static int ack(void *ctx,unsigned ch,unsigned flags,const uint8_t *data,unsigned n)
{
    (void)ctx;
    unsigned stream=ch==6;
    if ((ch!=4 && ch!=6) || flags || n!=6 || data[0]!=128 || data[1]!=4 ||
        data[2]!=8 || data[3]!=10+stream || data[4]!=16 || data[5]!=1) return 0;
    credits[stream]++;
    return 1;
}
static int16_t music[4*1920], guide[4*320];
int exercise(void)
{
    I30SecureChannel wire={.send=ack};
    Projection v={.wire=&wire,.window=(CE_HANDLE)1,.audio_output=&device,.audio_focused=1,
        .usb_audio=1,.playback=1,.audio_state=STREAMING,.audio_session=10,
        .guidance_state=STREAMING,.guidance_session=11,.diag=&counters};
    now=0xfffff000U;
    if (!start_shared_audio(&v,0,10) || !start_shared_audio(&v,1,11)) return 1;
    for (unsigned j=0;j<3U*OASIS_AUDIO_ROUNDS;j++) {
        unsigned blocks=1U<<(j%3);
        for (unsigned i=0;i<1920*blocks;i++) music[i]=4*(1+(writes+i/1920)%8000U);
        for (unsigned i=0;i<320*blocks;i++) guide[i]=1000;
        for (unsigned k=0;k<2;k++) {
            unsigned s=k^(j&1);
            if (!receive_shared_audio(&v,s,10+s,(uint8_t *)(s?guide:music),blocks*(s?640:3840))) return 2;
        }
        if (!j && (!pump_shared_audio(&v) || writes)) return 8;
        for (unsigned b=0;b<blocks;b++) {
            unsigned before=writes;
            now+=20;
            if (!(before%13)) {
                busy_writes=1;
                if (!pump_shared_audio(&v) || writes!=before || busy_writes) return 3;
                ++now;
            }
            if (!pump_shared_audio(&v) || writes!=before+1 || !last_pcm) return 4;
            for (unsigned i=0;i<3840;i+=2)
                if (last_pcm[i]+256U*last_pcm[i+1]!=1001+(writes-1)%8000U) return 5;
        }
        if (credits[0]!=j+1 || credits[1]!=j+1) return 6;
    }
    stop_shared_audio(&v,3);
    LocalFree(v.shared_audio);
    return writes!=7U*OASIS_AUDIO_ROUNDS || playback_attempts!=writes+(writes+12)/13 ||
           shared_audio_allocated ? 7 : 0;
}
