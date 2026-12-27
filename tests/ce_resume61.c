/* PC ARM projection, CE endpoint doubles, either a stub or the real AAC DLL. */
#define I30_GUIDANCE_TRIAL 1
#define I30_FIELD_DIAGNOSTICS 1
#define I30_RETURN15_TRIAL 1
#define OASIS_GRACE19 1
#define OASIS_OWNER54 1
#define OASIS_DEV48 1
#define OASIS_DEV49 1
#define OASIS_AUDIO50 4
#define OASIS_LC50 1
#define OASIS_LC_REJOIN50 1
#define OASIS_COMPACT54 1
#define OASIS_RETIRE56 1
#define OASIS_FOCUS57 1
#define OASIS_MEDIA_BURST 1
#define OASIS_MEDIA_REJOIN 1
#define OASIS_A009 1
#define OASIS_PROMPT_GAP 1
#define I30_PCM_CREDIT_TRIAL 1
#include <string.h>
#define OASIS_PCM_WINDOW 1
#define OASIS_PROMPT59 1
#define exercise unused_baseline
#include "ce_audio_preemption.c"
#undef exercise

static unsigned sent, decoded, unexpected, ping_size, fail_send;
#ifdef TEST_OPEN87
static Projection *during_open;
static unsigned opens87,stops87,loss87,gain87;
#endif
static uint8_t ping[8];
#ifdef REAL_LC61
static LC50 decoder61;
static uint8_t *slots[2];
#else
static uint8_t packet[18] __attribute__((aligned(4))) = {
    0,0,0,0,0,0,0,0,0,0,0xff,0xf1,0x4c,0x80,1,0x1f,0xfc,0
};
static uint8_t *slots[2]={packet,0};
#define length61 sizeof(packet)
#endif
static int send61(void *ctx,unsigned ch,unsigned flags,const uint8_t *msg,unsigned n)
{
    if (ch==0 && !flags && n>=4 && n<=8 && msg[0]==0 && msg[1]==PING) {
        ++sent;
        memcpy(ping,msg,n);
        ping[1]=12;
        ping_size=n;
        return !fail_send;
    }
#ifdef OASIS_PEER70
#ifdef TEST_OPEN87
    if (!ch && !flags && n==6 && !msg[0] && msg[1]==19 && msg[2]==8 &&
        msg[4]==16 && msg[5]==1 && (msg[3]==5 || msg[3]==6)) {
        if(msg[3]==5) ++loss87;
        else ++gain87;
        return 1;
    }
#endif
    if (ch==0 && !flags && n==6 && msg[1]==19 && msg[2]==8 &&
        (msg[3]==3 || msg[3]==6 || msg[3]==2) && !msg[5]) return 1;
#endif
    ++unexpected;
    return 0;
}
static const I30SecureChannel wire61 = {.send=send61,.audio_slots=slots};
static int open61(const uint8_t *asc,unsigned size)
{ return size!=2 || asc[0]!=0x11 || asc[1]!=0x90; }
static unsigned zero61(void) { return 0; }
#ifdef TEST_OPEN87
static int delayed87(const uint8_t *asc,unsigned size)
{
    if (++opens87==1) {
        if (TEST_OPEN87==2) during_open->window=(CE_HANDLE)2;
        else if (TEST_OPEN87==7) return 1;
        else if (TEST_OPEN87==8) during_open->requested_focus=NATIVE;
        else if (TEST_OPEN87==9) during_open->goodbye_sent=1;
        else now+=TEST_OPEN87==4 ? 1U : 2U;
    }
#ifdef REAL_LC61
    return decoder61.start(asc,size);
#else
    return open61(asc,size);
#endif
}
static unsigned closed87(void)
{
    ++stops87;
#ifdef REAL_LC61
    return decoder61.stop();
#else
    return 0;
#endif
}
#endif
static int step61(const uint8_t *data,unsigned bytes,unsigned framed,int16_t *output)
{
#ifdef REAL_LC61
    ++decoded;
    return decoder61.step(data,bytes,framed,output);
#else
    if (data!=packet+10 || bytes!=8 || !framed || !output) return 0;
    ++decoded;
    return 4096;
#endif
}
void o50(unsigned type,unsigned channel,unsigned value,unsigned length) {}
CE_HANDLE LoadLibraryW(const CE_WCHAR *path) { return 0; }
void (*GetProcAddressW(CE_HANDLE h,const CE_WCHAR *name))(void) { return 0; }
int FreeLibrary(CE_HANDLE h) { return 0; }

#ifdef REAL_LC61
int exercise(const LC50 *api, uint8_t *packet, unsigned length61, uint8_t *result)
#else
int exercise(void)
#endif
{
    Projection v = {
        .usb_audio=1, .playback=1, .wire=&wire61, .window=(CE_HANDLE)1,
        .requested_focus=PROJECTED, .granted_focus=PROJECTED,
        .audio_state=CONFIGURED, .state=STREAMING, .revoked_inflight=1,
        .audio_session=23, .paused_session=23, .audio_output=&device,
        .audio_focused=1, .media_grant=1, .resume_phase=RESUME_GRANTED,
        .resume_picture=1, .input_picture=1, .shared_audio=&shared_audio_storage,
        .lc={.lib=(CE_HANDLE)1,.step=step61,.used=zero61,.start=open61,.stop=zero61}
    };
#ifdef REAL_LC61
    slots[0]=packet;
    decoder61=*api;
    v.lc=*api;
    v.lc.step=step61;
#endif
    i30_trial_channels_init(v.shared_audio);
    v.shared_audio->receiving=slots;
    now=0xffffff00U; /* deadline wraps */
#ifdef OASIS_PEER70
    /* Enter through actual START and phone focus messages, no staged grant. */
    const uint8_t release[]={0,18,8,4}, gain[]={0,18,8,1}, prompt[]={0,18,8,3};
    const uint8_t start[]={128,1,8,23,16,0};
    v.rendered=1;
    v.resume_phase=RESUME_OFF;
    v.revoked_inflight=0;
#ifdef TEST_LATE71
    if (!audio_focus(&v,release,sizeof(release))) return 70;
#if CASE61==71
    v.input_picture=0;
#elif CASE61==72
    v.await_restart_picture=1;
#elif CASE61==73
    v.requested_focus=NATIVE;
#elif CASE61==74
    v.resume_picture=0;
#endif
#endif
    if (!audio_message(&v,0,START,start,sizeof(start)) || v.audio_state!=STREAMING) return 71;
#ifdef TEST_LATE71
    if (!audio_message(&v,0,DATA,packet,length61) || decoded || writes || sent ||
        v.resume_phase!=RESUME_PAUSED || v.audio_state!=CONFIGURED) return 75;
#else
    if (!audio_focus(&v,release,sizeof(release)) || v.resume_phase!=RESUME_PAUSED ||
        v.audio_focused || v.audio_output || v.audio_state!=CONFIGURED) return 72;
#endif
    if (!audio_focus(&v,prompt,sizeof(prompt)) || !media_barrier(&v) || sent || v.media_grant) return 73;
    if (!audio_focus(&v,gain,sizeof(gain)) || v.resume_phase!=RESUME_GRANTED) return 74;
#endif
#if defined(TEST_LATE71) && CASE61>=71
    return !media_barrier(&v) || sent || v.resume_picture || decoded || writes || unexpected ? 76 : 0;
#endif
    if (!media_barrier(&v) || sent!=1 || v.resume_phase!=RESUME_WAIT) return 1;
    uint8_t old[8];
    unsigned old_length=ping_size;
    memcpy(old,ping,old_length);
#ifdef TEST_OPEN87
    during_open=&v;
    v.lc.start=delayed87;
    v.lc.stop=closed87;
    now+=2999;
    media_echo(&v,old,old_length);
    if (v.resume_phase!=RESUME_READY || v.lc.active) return 80;
    if (TEST_OPEN87==3) v.renewed_echo=1;
    if (TEST_OPEN87==6) fail_send=1;
    int first87=audio_message(&v,0,DATA,packet,length61);
    if (opens87!=1 || unexpected || writes) return 81;
    if (TEST_OPEN87==4)
        return !first87 || decoded!=1 || sent!=1 || !v.lc.active || v.audio_state!=STREAMING ? 82 : 0;
    if (TEST_OPEN87==7) return first87 || v.lc.active || sent!=1 || decoded ? 83 : 0;
    if (v.lc.active || stops87!=1 || decoded || v.audio_state!=CONFIGURED ||
        shared_audio_storage.pending[0]) return 84;
    if (TEST_OPEN87==6) return first87 || sent!=2 ? 85 : 0;
    if (!first87) return 86;
    if (TEST_OPEN87==8 || TEST_OPEN87==9)
        return v.resume_phase!=RESUME_OFF || sent!=1 || gain87 || loss87 ? 96 : 0;
    if (TEST_OPEN87==2) {
        if (sent!=1 || loss87!=1 || !v.restore_focus || v.resume_phase!=RESUME_PAUSED ||
            v.audio_output || v.audio_focused || v.resume_picture) return 87;
        v.window=(CE_HANDLE)1;
        v.resume_picture=v.input_picture=1;
        if (!restore_media_focus57(&v) || gain87!=1 || !media_barrier(&v)) return 88;
    } else if (TEST_OPEN87==3) {
        return !audio_message(&v,0,DATA,packet,length61) || sent!=1 || decoded || writes || unexpected ? 89 : 0;
    }
    if (sent!=2 || v.resume_phase!=RESUME_WAIT) return 90;
    media_echo(&v,old,old_length);
    if (v.resume_phase!=RESUME_WAIT || decoded || writes) return 91;
    if (TEST_OPEN87==5) {
        const uint8_t stop[]={128,2};
        if (!audio_message(&v,0,STOP,stop,sizeof(stop))) return 92;
        media_echo(&v,ping,ping_size);
        return v.resume_phase!=RESUME_OFF || v.lc.active || v.revoked_inflight || decoded ||
            writes || unexpected || sent!=2 ? 93 : 0;
    }
    media_echo(&v,ping,ping_size);
    if (v.resume_phase!=RESUME_READY || !audio_message(&v,0,DATA,packet,length61) ||
        opens87!=2 || decoded!=1 || sent!=2 || v.renewed_echo || unexpected ||
        v.audio_state!=STREAMING || v.shared_audio->pending[0]!=1) return 94;
#ifdef REAL_LC61
    memcpy(result,v.shared_audio->decoded[0],4096);
#endif
    lc50_stop(&v.lc);
    return stops87!=2 || v.lc.active ? 95 : 0;
#endif
#if CASE61==1
    media_echo(&v,old,old_length);
    if (v.resume_phase!=RESUME_READY) return 2;
#endif
    now+=3000;
#if CASE61==2
    media_echo(&v,old,old_length); /* last permitted tick */
    if (!audio_message(&v,0,DATA,packet,length61) ||
        decoded!=1 || unexpected || sent!=1 || v.audio_state!=STREAMING) return 3;
    return 0;
#endif
    ++now;
    media_echo(&v,old,old_length);
#if CASE61==3
    uint8_t stop[]={128,2};
    if (!audio_message(&v,0,STOP,stop,sizeof(stop)) || v.resume_phase!=RESUME_OFF ||
        v.revoked_inflight || !media_barrier(&v) || sent!=1) return 4;
    return 0;
#elif CASE61==4
    v.close_pending=1;
#elif CASE61==5
    v.audio_session=25;
#elif CASE61==6
    v.media_grant=0;
#elif CASE61==7
    v.goodbye_sent=1;
#elif CASE61==8
    packet[10]=0;
#elif CASE61==9
    v.input_picture=0;
#elif CASE61==10
    v.requested_focus=NATIVE;
#elif CASE61==11
    fail_send=1;
#endif
    int ok=audio_message(&v,0,DATA,packet,length61);
    if (decoded || writes || unexpected || v.audio_state!=CONFIGURED) return 5;
#if CASE61==11
    return ok || sent!=2 ? 6 : 0;
#elif CASE61>=4
    return !ok || sent!=1 ? 7 : 0;
#elif !defined(OASIS_RESUME61)
    return !ok || sent!=1 || !media_barrier(&v) || sent!=1 ? 8 : 0;
#else
    if (!ok || v.resume_phase!=RESUME_WAIT || sent!=2) return 9;
    media_echo(&v,old,old_length);
    if (!audio_message(&v,0,DATA,packet,length61) ||
        v.resume_phase!=RESUME_WAIT || sent!=2 || decoded || writes || unexpected) return 10;
#if CASE61==0
    now+=3001;
    if (!audio_message(&v,0,DATA,packet,length61) || sent!=2 || decoded ||
        unexpected || writes || v.audio_state!=CONFIGURED) return 11;
#else
    media_echo(&v,ping,ping_size);
    if (v.resume_phase!=RESUME_READY || !audio_message(&v,0,DATA,packet,length61) ||
        sent!=2 || decoded!=1 || v.audio_state!=STREAMING || v.renewed_echo ||
        v.shared_audio->pending[0]!=1 || unexpected) return 12;
#ifdef REAL_LC61
    memcpy(result,v.shared_audio->decoded[0],4096);
    if (v.lc.stop()) return 13;
#endif
#endif
    return 0;
#endif
}
