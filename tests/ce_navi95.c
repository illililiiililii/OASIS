/* Exercise actual PC-only audio focus replies. Never generate a media action. */
#define OASIS_FLOW_FIXTURE94 1
#define OASIS_PROMPT92 1
#define OASIS_CARRY93 1
#define OASIS_FLOW94 1
#define OASIS_RETRY94 1
#define OASIS_READY95 1
#define OASIS_PLAYBACK_FOUR 1
#include "ce_prompt92.c"

static unsigned sent95, reply95, reject95;
static int receive95(void *ctx,unsigned channel,unsigned flags,const uint8_t *b,unsigned n)
{
    if (channel || flags || n!=6 || b[0] || b[1]!=19 || b[2]!=8 ||
        b[4]!=16 || b[5]) return 0;
    ++sent95;
    reply95=b[3];
    return !reject95;
}
static const I30SecureChannel wire95={.send=receive95,.audio_slots=slots};

static int ask95(Projection *v,unsigned request,unsigned expected)
{
    uint8_t data[]={0,18,8,request};
    unsigned before=sent95;
    return audio_focus(v,data,sizeof(data)) && sent95==before+1 && reply95==expected;
}

int exercise(void)
{
    const Projection base={.wire=&wire95,.window=(CE_HANDLE)1,.usb_audio=1,.playback=1,
        .external91=1,.audio_focused=1,.audio_output=&device,.media_grant=1,
        .state=STREAMING,.rendered=1,.input_picture=1,.requested_focus=PROJECTED,
        .granted_focus=PROJECTED,.guidance_state=CONFIGURED};
    Projection v=base;
#ifdef OASIS_COMBINED95
    const unsigned guidance=1;
#elif defined(OASIS_NAVI95)
    const unsigned guidance=7;
#else
    const unsigned guidance=2;
#endif
    if (!ask95(&v,1,6) || !v.media_grant || !ask95(&v,3,guidance) ||
        v.media_grant || !v.audio_focused || v.audio_output!=&device) return 1;
    if (!ask95(&v,3,2) || !ask95(&v,1,6) || !ask95(&v,2,2)) return 2;
    if (!ask95(&v,4,3) || v.media_grant || v.audio_focused || v.audio_output) return 3;
    if (!ask95(&v,3,2) || !ask95(&v,1,6) || !ask95(&v,3,guidance)) return 4;
#define KEEP(field,value,expected,reason) do { v=base; v.field=(value); \
    if (!ask95(&v,3,expected)) return (reason); } while(0)
    KEEP(external91,0,2,5);
    KEEP(usb_audio,0,3,6);
    KEEP(playback,0,3,7);
    KEEP(window,(CE_HANDLE)2,3,8);
    KEEP(media_grant,0,2,9);
    KEEP(state,CONFIGURED,2,10);
    KEEP(rendered,0,2,11);
    KEEP(input_picture,0,2,12);
    KEEP(await_restart_picture,1,2,13);
    KEEP(requested_focus,0,2,14);
    KEEP(granted_focus,0,2,15);
    KEEP(goodbye_sent,1,2,16);
    KEEP(close_pending,1,2,17);
    KEEP(stock_focus_pending,1,2,18);
    KEEP(output_preempted,1,2,19);
    KEEP(audio_focused,0,2,20);
    KEEP(audio_output,0,2,21);
    KEEP(guidance_state,STREAMING,2,22);
    KEEP(mic_active,1,2,23);
    KEEP(mic_pending,1,2,24);
    deny_acquire=1;
    KEEP(audio_output,0,3,25);
    deny_acquire=0;
#ifdef CHECK_REACQUIRE182
    /* A previous mixer ticket was cancelled by a display interruption.
     * A failed acquisition, or one interrupted while opening, cannot clear it. */
    v=base;
    v.output_preempted=1;
    v.audio_output=0;
    v.audio_focused=v.media_grant=0;
    deny_acquire=1;
    if (!ask95(&v,1,3) || !v.output_preempted || v.audio_output) return 29;
    deny_acquire=0;
    preempt_acquire=&v;
    if (!ask95(&v,1,3) || !v.output_preempted || v.audio_output) return 30;
    preempt_acquire=0;
    v.window=base.window;
    if (!ask95(&v,1,6) || !v.media_grant || v.audio_output!=&device) return 31;
    if (!ask95(&v,3,guidance) || v.output_preempted || writes || credits) return 32;
    if (!ask95(&v,4,3) || v.audio_output) return 33;
    /* Direct guidance acquisition still lacks a pre-existing media grant. */
    v.output_preempted=1;
    if (!ask95(&v,3,2) || v.output_preempted || v.media_grant || writes || credits) return 34;
    if (!ask95(&v,4,3) || v.audio_output) return 35;
#endif
    v=base;
    uint8_t malformed[]={0,18,8};
    if (!audio_focus(&v,malformed,sizeof(malformed)) || reply95!=3 || v.audio_focused) return 26;
    v=base;
    reject95=1;
    uint8_t msg[]={0,18,8,3};
    unsigned before=sent95;
    if (audio_focus(&v,msg,sizeof(msg)) || sent95!=before+1 || reply95!=guidance) return 27;
    if (writes || credits || mic_reads || capture_attempts) return 28;
    return 0;
}
