/* Samsung payload cadence on ARM, no USB driver or speaker. A continuous
 * 15 x 8192-byte run spans exactly 32 WaveOut blocks. Alternate prompts
 * (20/40/80 ms) and full volume, then lose display mid-session. */
#define I30_GUIDANCE_TRIAL 1
#define I30_FIELD_DIAGNOSTICS 1
#define OASIS_JOIN_20 1
#define OASIS_PAIR_MULTIBLOCK 1
#define OASIS_MEDIA_BURST 1
#define OASIS_MEDIA_REJOIN 1
#define exercise previous_exercise
#include "ce_audio_preemption.c"
#undef exercise

#ifndef OASIS_CYCLES
#define OASIS_CYCLES 4
#endif
static unsigned credits[2], echo_size;
static uint8_t echo_data[8];
static int sink(void *ctx,unsigned ch,unsigned flags,const uint8_t *data,unsigned n)
{
    (void)ctx;
    if (flags) return 0;
    if (!ch && n==6 && data[1]==19) return 1;
    if (!ch && n>=4 && n<=8 && data[1]==11) {
        for (unsigned i=0;i<n;i++) echo_data[i]=data[i];
        echo_data[1]=12;
        echo_size=n;
        return 1;
    }
    unsigned s=ch==6;
    if ((ch!=4 && ch!=6) || n!=6 || data[0]!=128 || data[1]!=4 ||
        data[2]!=8 || data[3]!=10+s || data[4]!=16 || data[5]!=1) return 0;
    ++credits[s];
    return 1;
}

static uint8_t music[8202], prompt[2570];
int exercise(void)
{
    I30SecureChannel wire={.send=sink};
    Projection v={.wire=&wire,.window=(CE_HANDLE)1,.audio_output=&device,.audio_focused=1,
        .usb_audio=1,.playback=1,.audio_state=STREAMING,.audio_session=10,
        .state=STREAMING,.granted_focus=PROJECTED,.guidance_state=CONFIGURED,.diag=&counters};
    uint8_t start[]={128,1,8,11,16,0}, stop[]={128,2}, gain[]={0,18,8,1};
    now=0xfffff000U;
    if (!start_shared_audio(&v,0,10)) return 1;
    for (unsigned i=10;i<sizeof(prompt);i+=2) {
        prompt[i]=0xe8; prompt[i+1]=3;
    }
    for (unsigned cycle=0;cycle<OASIS_CYCLES;cycle++) {
        unsigned sent=0;
        if (cycle && cycle%4==1) {
            v.window=(CE_HANDLE)2;
            if (!yield_preempted_audio(&v) || v.audio_output) return 2;
            v.window=(CE_HANDLE)1;
            echo_size=0;
            if (!audio_focus(&v,gain,sizeof(gain))) return 3;
            v.resume_picture=1;
            if (!media_barrier(&v) || !echo_size) return 4;
            media_echo(&v,echo_data,echo_size);
        }
        for (unsigned i=0;i<32;i++) {
            unsigned beat=i%8;
            if (!beat && !guidance_message(&v,0,START,start,sizeof(start))) return 5;
            if (beat==0 || beat==1 || beat==3) {
                if (!guidance_message(&v,0,DATA,prompt,10+(beat+1)*640)) return 6;
            }
            if (beat==7 && !guidance_message(&v,0,STOP,stop,sizeof(stop))) return 7;
            if (sent*8192<(i+1)*3840) {
                unsigned sample=4*(1+(cycle*15+sent)%7000);
                for (unsigned k=10;k<sizeof(music);k+=2) {
                    music[k]=(uint8_t)sample;
                    music[k+1]=(uint8_t)(sample>>8);
                }
                if (!audio_message(&v,0,DATA,music,sizeof(music))) return 8;
                ++sent;
            }
            unsigned before=writes;
#ifndef OASIS_A009 /* A009 starts on the first complete pair. */
            if (!i && (!cycle || cycle%4==1) && (!pump_shared_audio(&v) || writes!=before)) return 9;
#endif
            now+=20;
            if (before%13==0) {
                busy_writes=1;
                if (!pump_shared_audio(&v) || writes!=before || busy_writes) return 10;
                ++now;
            }
            if (!pump_shared_audio(&v) || writes!=before+1 || !last_pcm) return 11;
            for (unsigned k=0;k<3840;k+=2) {
                unsigned x=1+(cycle*15+(i*3840+k)/8192)%7000;
                unsigned expected=beat==7?4*x:1000+x;
                if (last_pcm[k]+256U*last_pcm[k+1]!=expected) return 12;
            }
        }
        if (credits[0]!=(cycle+1)*15 || credits[1]!=(cycle+1)*12) return 13;
    }
    release_audio(&v);
    LocalFree(v.shared_audio);
    return writes!=32*OASIS_CYCLES || shared_audio_allocated || acquires+1!=releases ? 14:0;
}
