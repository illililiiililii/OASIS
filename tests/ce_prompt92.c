/* PC ARM. A 16 kHz mono ramp, no external endpoint, no captured audio. */
#define OASIS_CHECK_PROMPT92 1
#define I30_GUIDANCE_TRIAL 1
#define I30_FIELD_DIAGNOSTICS 1
#define OASIS_PC_SW88 1
#define OASIS_EXTERNAL91 1
#define OASIS_COMPACT54 1
#define OASIS_MEDIA_BURST 1
#define OASIS_LC50 1
#define OASIS_AUDIO50 4
#define OASIS_A009 1
#define OASIS_PROMPT_GAP 1
#define OASIS_MEDIA_REJOIN 1
#define OASIS_OWNER54 1
#define OASIS_GRACE19 1
#define OASIS_LC_REJOIN50 1
#define OASIS_RETIRE56 1
#define OASIS_FOCUS57 1
#define I30_RETURN15_TRIAL 1
#define I30_PCM_CREDIT_TRIAL 1
#define OASIS_PCM_WINDOW 1
#define OASIS_JOIN_20 1
#define OASIS_DEV48 1
#define OASIS_DEV49 1
#define OASIS_PROMPT59 1
#define OASIS_RECLAIM59 1
#define exercise prior_exercise
#include "ce_audio_preemption.c"
#undef exercise

void o50(unsigned type,unsigned channel,unsigned value,unsigned length) {}

static uint8_t message[2058], *slots[]={0,message};
static unsigned credits,submitted,peak,peak_writes,loss92;

static void result92(Projection *v)
{
    /* Emit only synthetic counters into the isolated ARM test harness. */
    volatile uint32_t *r=(volatile uint32_t *)0x10a000;
    r[0]=submitted;
    r[1]=credits;
    r[2]=writes;
    r[3]=peak;
    r[4]=peak_writes;
    r[5]=v->shared_audio->guide_bytes;
    r[6]=now-500U;
    r[7]=bad_pcm;
#ifdef OASIS_TEST_SLOTS93
    r[8]=busy93;
#endif
}
#ifdef FRESH100
static unsigned requested100,answers100,credits100;
#endif
#ifdef VIDEO101
static unsigned video_acks101,video_deny101;
#endif
static int credit92(void *ctx,unsigned channel,unsigned flags,const uint8_t *b,unsigned n)
{
#ifdef VIDEO101
    if (channel==VIDEO_CHANNEL && !flags && n==6 && b[0]==128 && b[1]==4 &&
        b[2]==8 && b[3]==71 && b[4]==16 && b[5]==1) {
        if (video_deny101) return 0;
        ++video_acks101;
        return 1;
    }
#endif
#ifdef FRESH100
    if (requested100 && !channel && !flags && n==6 && b[0]==0 && b[1]==19 &&
        b[2]==8 && b[3]==2 && b[4]==16 && b[5]==0) return ++answers100==requested100;
    if (requested100 && channel==6 && !flags && n==6 && b[0]==128 && b[1]==4 &&
        b[2]==8 && b[3]==37+requested100 && b[4]==16 && b[5]==1) return ++credits100==1;
#endif
    if (!channel && !flags && n==6 && b[0]==0 && b[1]==19 && b[2]==8 && b[3]==3 &&
        b[4]==16 && b[5]==1) {
        ++loss92;
#ifdef FAIL_FOCUS100
        return 0;
#else
        return 1;
#endif
    }
    if (channel!=6 || flags || n!=6 || b[0]!=128 || b[1]!=4 || b[2]!=8 ||
        b[3]!=37 || b[4]!=16 || b[5]!=1 || credits>=submitted) return 0;
    ++credits;
    return 1;
}

static int packet92(Projection *v)
{
    for (unsigned i=0;i<1024;++i) {
        unsigned x=(submitted*1024+i)&16383U;
        message[10+i*2]=(uint8_t)x;
        message[11+i*2]=(uint8_t)(x>>8);
    }
    if (!guidance_message(v,0,DATA,message,sizeof(message))) return 0;
    ++submitted;
    if (v->shared_audio->pending[1]>peak) peak=v->shared_audio->pending[1];
    return 1;
}

static int poll92(Projection *v)
{
    unsigned before=writes;
#ifdef TRACE_BUSY96
    poll_owner96=v;
#endif
#ifdef WAVE95
    device.handle=(HWAVEOUT)1;
    device.prepared=(1U<<I30_PLAYBACK_SLOTS)-1U;
    for (unsigned i=0;i<I30_PLAYBACK_SLOTS;++i)
        device.slots[i].dwFlags=WHDR_PREPARED|(free93[i]>now ? WHDR_INQUEUE : free93[i] ? WHDR_DONE : 0);
#endif
    if (!pump_shared_audio(v) || bad_pcm || !v->audio_focused || !v->audio_output ||
        v->shared_audio->ack_failed || v->shared_audio->pending[1]!=submitted-credits ||
        credits*1024U>(writes+1U)*320U || writes-before>2U) return 0;
    if (writes-before>peak_writes) peak_writes=writes-before;
    return 1;
}

#ifdef OASIS_LAST151
#include "ce_last151.h"
#elif defined(OASIS_FIXTURE123)
#include "ce_commit123.h"
#elif defined(OASIS_SHORT120)
#include "ce_short120.h"
#elif !defined(OASIS_FLOW_FIXTURE94)
int exercise(void)
{
    const I30SecureChannel wire={.send=credit92,.audio_slots=slots};
    Projection v={.wire=&wire,.window=(CE_HANDLE)1,.audio_output=&device,.usb_audio=1,
                  .external91=1,.audio_focused=1,.guidance_state=CONFIGURED};
    static const uint8_t start[]={0x80,1,8,37,16,0},stop[]={0x80,2};
    if (!guidance_message(&v,0,START,start,sizeof(start))) return 1;
    for (unsigned i=0;i<40;++i) {
        if (now!=500U+i*64U) return 22;
        if (!packet92(&v)) {
#ifdef OASIS_JITTER93
            if (peak!=8 || submitted-credits!=8 || v.shared_audio->guide_bytes!=16384 ||
                v.shared_audio->ack_failed || peak_writes!=2 || bad_pcm) return 20;
            result92(&v);
            return 0;
#elif defined(OASIS_PROMPT92)
            return 2;
#else
            if (peak!=8 || submitted-credits!=8 || v.shared_audio->guide_bytes!=16384 ||
                v.shared_audio->ack_failed || peak_writes!=1 || bad_pcm) return 3;
            result92(&v);
            return 0;
#endif
        }
#ifdef OASIS_JITTER93
        /* Same 64ms arrival spacing and 32ms average poll interval.
         * Keep every elapsed millisecond and compare fixed alternating loads. */
        static const unsigned spans[][4]={
            {32,32,32,32},{8,56,56,8},{8,16,40,64},{64,24,24,16},
            {40,24,16,48},{12,52,12,52},{8,8,48,64},{20,44,44,20}
        };
        _Static_assert(OASIS_JITTER93>=0 && OASIS_JITTER93<8,"fixture index");
        const unsigned *span=spans[OASIS_JITTER93];
        if (span[0]+span[1]+span[2]+span[3]!=128 ||
            (span[0]!=64 && span[0]+span[1]!=64 && span[0]+span[1]+span[2]!=64))
            return 21;
        for (unsigned j=0,at=0;j<4;++j) {
            unsigned half=(at>=64);
            at+=span[j];
            if (half!=(i&1U)) continue;
            now+=span[j];
#else
        for (unsigned j=0;j<2;++j) {
            now+=32;
#endif
            if (!poll92(&v)) return 4;
        }
    }
#ifndef OASIS_PROMPT92
    return 5;
#else
    for (unsigned j=0;j<10 && writes<128;++j) {
        now+=32;
        if (!poll92(&v)) return 6;
    }
    if (bad_pcm || writes!=128 || credits!=40 || v.shared_audio->guide_bytes ||
        v.shared_audio->audio.queue.used[1] || peak_writes!=2 || peak>=8) return 7;
    result92(&v);
    /* An idle gap must not grant the next packet extra slots. */
    now+=5000;
    if (!packet92(&v) || !poll92(&v) || writes!=128) return 8;
    now+=90;
    busy_writes=1;
    if (!poll92(&v) || writes!=128 || !v.busy_deadline) return 9;
    now+=10;
    if (!poll92(&v) || writes!=129 || v.busy_deadline) return 10;
    if (!guidance_message(&v,0,STOP,stop,sizeof(stop)) ||
        v.shared_audio->guide_bytes || v.shared_audio->pending[1] || credits!=40) return 11;
    if (!guidance_message(&v,0,START,start,sizeof(start))) return 12;
    for (unsigned i=0;i<8;++i) if (!packet92(&v)) return 13;
    if (packet92(&v) || v.shared_audio->guide_bytes!=16384 || credits!=40) return 14;
    if (prompt_status92(&v,CONTROL,DATA,sizeof(message))!=1 ||
        prompt_status92(&v,0,DATA,11)!=2 ||
        prompt_status92(&v,0,DATA,sizeof(message))!=6) return 16;
    v.audio_focused=0;
    if (prompt_status92(&v,0,DATA,sizeof(message))!=4) return 17;
    v.audio_focused=1;
    v.shared_audio->ack_failed=1;
    if (prompt_status92(&v,0,DATA,sizeof(message))!=5) return 18;
    v.shared_audio->ack_failed=0;
    v.window=(CE_HANDLE)2;
    now+=120;
    if (!pump_shared_audio(&v) || v.audio_focused || v.audio_output ||
        writes!=129 || credits!=40 || v.shared_audio->pending[1] || loss92!=1) return 15;
    if (prompt_status92(&v,0,DATA,sizeof(message))!=3) return 19;
    return 0;
#endif
}
#endif
