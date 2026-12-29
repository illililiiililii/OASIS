/* Synthetic 16 kHz mono producer independent of receiver pacing. */
#define OASIS_FLOW_FIXTURE94 1
#define OASIS_PROMPT92 1
#define OASIS_CARRY93 1
#define OASIS_TEST_SLOTS93 1
#define OASIS_PLAYBACK_FOUR 1
#include "ce_prompt92.c"

static unsigned waited,delays,longest,last_lag,serviced;
#ifdef WAKE94
_Static_assert(WAKE94>=4 && WAKE94<=64,"test poll delay");
#else
#define WAKE94 4
#endif
static unsigned bad_sleep,inject;
void Sleep(uint32_t ms)
{
    if (ms!=4) ++bad_sleep;
    /* An artificial device poll can resume late, never earlier than requested. */
    now+=WAKE94;
    waited+=WAKE94;
}
static int service94(void *opaque)
{
    Projection *v=opaque;
    ++serviced;
    return poll92(v);
}
static int room(Projection *v)
{
#ifdef OASIS_FLOW94
    return room94(v,0,DATA,message,sizeof(message),service94);
#else
    return 1;
#endif
}

#if defined(OASIS_FLOW94)
static int no_progress(void *context) { ++serviced; return 1; }
static int fail_service(void *context) { ++serviced; return 0; }
static int replace_session(void *context)
{
    ++serviced;
    ++((Projection *)context)->guidance_session;
    return 1;
}
static int preempt(void *context)
{
    ++serviced;
    Projection *v=context;
    v->window=(CE_HANDLE)2;
    return pump_shared_audio(v);
}
static int safeguards(void)
{
    const I30SecureChannel wire={.send=credit92,.audio_slots=slots};
    Projection v={.wire=&wire,.window=(CE_HANDLE)1,.audio_output=&device,.usb_audio=1,
                  .external91=1,.audio_focused=1,.guidance_state=CONFIGURED};
    static const uint8_t start[]={0x80,1,8,37,16,0};
    if (!guidance_message(&v,0,START,start,sizeof(start))) return 21;
    for (unsigned i=0;i<8;++i)
        if (!room(&v) || !packet92(&v)) return 22;
    if (serviced || waited || packet92(&v)) return 23;
    if (!room94(&v,CONTROL,CLOSE,message,sizeof(message),no_progress) ||
        !room94(&v,0,STOP,message,2,no_progress) ||
        !room94(&v,0,DATA,message,11,no_progress) ||
        room94(&v,0,DATA,message+1,sizeof(message),no_progress)) return 24;
    v.busy_deadline=now+250U;
    if (!room(&v)) return 25;
#ifdef OASIS_READY95
    if (pressure95(&v)!=L'B') return 34;
    v.shared_audio->tail_armed=1;
    if (!room(&v) || pressure95(&v)!=L'T') return 35;
    v.shared_audio->tail_armed=0;
#endif
    v.busy_deadline=0;
    v.audio_state=STREAMING;
    if (!room(&v)) return 26;
#ifdef OASIS_READY95
    if (pressure95(&v)!=L'M') return 36;
#endif
    v.audio_state=CONFIGURED;
    if (serviced || waited || credits || writes) return 27;
    if (!room94(&v,0,DATA,message,sizeof(message),no_progress) ||
        serviced!=21 || waited!=84 || packet92(&v)) return 28;
#ifdef OASIS_READY95
    if (pressure95(&v)!=L'Q') return 37;
#endif
    if (room94(&v,0,DATA,message,sizeof(message),fail_service) || serviced!=22) return 29;
    if (room94(&v,0,DATA,message,sizeof(message),replace_session) || serviced!=23) return 30;
    v.guidance_session=37;
    v.goodbye_sent=1;
    if (room(&v) || serviced!=23) return 31;
    v.goodbye_sent=0;
    if (room94(&v,0,DATA,message,sizeof(message),preempt) || serviced!=24) return 32;
    if (writes || credits || loss92!=1 || v.audio_focused || v.audio_output ||
        v.shared_audio->pending[1] || v.shared_audio->guide_bytes) return 33;
    return 0;
}
#endif

int exercise(void)
{
#ifdef GUARDS94
    return safeguards();
#endif
    const I30SecureChannel wire={.send=credit92,.audio_slots=slots};
    Projection v={.wire=&wire,.window=(CE_HANDLE)1,.audio_output=&device,.usb_audio=1,
                  .external91=1,.audio_focused=1,.guidance_state=CONFIGURED};
    static const uint8_t start[]={0x80,1,8,37,16,0},stop[]={0x80,2};
    if (!guidance_message(&v,0,START,start,sizeof(start))) return 1;
    for (unsigned i=0;i<40;++i) {
        const unsigned due=500U+i*PERIOD94;
        while(now<due) {
            now+=due-now>16U ? 16U : due-now;
            if (!poll92(&v)) return 2;
        }
#ifdef PRIOR95
        if (!inject && prompt_status92(&v,0,DATA,sizeof(message))==6 &&
            (v.shared_audio->audio.queue.used[1]==I30_MIX_BLOCK_BYTES ||
             v.shared_audio->length[1]-v.shared_audio->offset[1]>640U)) {
            /* Put the last ordinary poll immediately before dispatch. */
            if (v.shared_audio_due>v.shared_audio_time)
                now+=(unsigned)(v.shared_audio_due-v.shared_audio_time);
            inject=1;
            busy_writes=PRIOR95;
            if (!poll92(&v) || !v.busy_deadline ||
                v.shared_audio->audio.queue.used[1]!=I30_MIX_BLOCK_BYTES ||
                prompt_status92(&v,0,DATA,sizeof(message))!=6) return 12;
        }
#endif
#ifdef REJECT94
        if (!inject && prompt_status92(&v,0,DATA,sizeof(message))==6) {
            inject=1;
            busy_writes=REJECT94;
        }
#endif
        const unsigned before=now;
        if (!room(&v)) return 3;
        if (bad_sleep || now-before>84U+(WAKE94-4U) || serviced*WAKE94!=waited) return 4;
        if (now>before) ++delays;
        if (now-before>longest) longest=now-before;
        last_lag=now-due;
        if (!packet92(&v)) {
            if (submitted-credits!=8 || v.shared_audio->guide_bytes!=16384 ||
                prompt_status92(&v,0,DATA,sizeof(message))!=6) return 5;
#if defined(OASIS_READY95) && defined(PRIOR95) && PRIOR95==99
            if (pressure95(&v)!=L'W' || v.busy_deadline!=550U ||
                writes!=14 || waited!=84 || busy_writes!=77) return 38;
#endif
            break;
        }
        if (!poll92(&v)) return 6;
    }
    if (submitted==40) {
        for (unsigned i=0;i<50 && writes<128;++i) {
            now+=16;
            if (!poll92(&v)) return 7;
        }
        if (writes!=128 || credits!=40 || v.shared_audio->pending[1] ||
            v.shared_audio->guide_bytes || v.shared_audio->audio.queue.used[1]) return 8;
    }
    if (peak>8 || bad_pcm || peak_writes>2 || v.shared_audio->ack_failed) return 9;
#ifdef REJECT94
    if (!inject || busy_writes==REJECT94) return 11;
#endif
#ifdef PRIOR95
    if (!inject || busy_writes==PRIOR95) return 13;
#endif
    result92(&v);
    volatile uint32_t *r=(volatile uint32_t *)0x10a000;
    r[9]=delays; r[10]=waited; r[11]=longest; r[12]=last_lag;
    if (!guidance_message(&v,0,STOP,stop,sizeof(stop)) || v.shared_audio->pending[1]) return 10;
    return 0;
}
