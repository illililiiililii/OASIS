/* Interrupt a real shared output ticket, then require fresh media and prompt requests. */
#define OASIS_FLOW_FIXTURE94 1
#define OASIS_PROMPT92 1
#define OASIS_CARRY93 1
#define OASIS_FLOW94 1
#define OASIS_RETRY94 1
#define OASIS_READY95 1
#define OASIS_PLAYBACK_FOUR 1
#define OASIS_NAVI95 1
#define OASIS_REACQUIRE182 1
#define INTERRUPT_COPY183 1
#include "ce_prompt92.c"


static unsigned session183, expected183, focus183, losses183, wrong183;
static int send183(void *ctx,unsigned ch,unsigned flags,const uint8_t *b,unsigned n)
{
    if (n!=6 || flags || b[2]!=8 || b[4]!=16) return 0;
    if (ch==6 && b[0]==128 && b[1]==4 && b[3]==session183 && b[5]==1) {
        ++credits;
        return 1;
    }
    if (ch || b[0] || b[1]!=19) return 0;
    if (b[3]==3 && b[5]==1) {
        ++losses183;
        return 1;
    }
    if (b[3]!=expected183 || b[5]) ++wrong183;
    ++focus183;
    return 1;
}

static int ask183(Projection *v, unsigned code,unsigned reply)
{
    uint8_t req[]={0,18,8,code};
    unsigned before=focus183;
    expected183=reply;
    return audio_focus(v,req,sizeof(req)) && focus183==before+1 && !wrong183;
}

static int emit183(Projection *v,unsigned session)
{
    uint8_t start[]={128,1,8,session,16,0};
    session183=session;
    if (!guidance_message(v,0,START,start,sizeof(start))) return 1;
    for (unsigned i=0;i<320;++i) {
        unsigned value=session==37 ? 10000+i : i;
        message[10+2*i]=value;
        message[11+2*i]=value>>8;
    }
    if (!guidance_message(v,0,DATA,message,650)) return 2;
    for (unsigned i=0;i<8 && writes+losses183<session-36;++i) {
        now+=4;
        if (!pump_shared_audio(v)) return 3;
    }
    return 0;
}

int exercise(void)
{
    const I30SecureChannel wire={.send=send183,.audio_slots=slots};
    Projection v={.wire=&wire,.window=(CE_HANDLE)1,.usb_audio=1,.playback=1,
        .external91=1,.state=STREAMING,.rendered=1,.input_picture=1,
        .requested_focus=PROJECTED,.granted_focus=PROJECTED,.guidance_state=CONFIGURED};
#ifdef OASIS_COMBINED95
    const unsigned guidance=1;
#else
    const unsigned guidance=7;
#endif
    if (!ask183(&v,1,6) || !ask183(&v,3,guidance)) return 1;
    interrupt183=&v;
    int rc=emit183(&v,37);
    if (rc) return 10+rc;
    if (!v.output_preempted) return 18;
    if (writes || losses183!=1 || interrupt183 || v.audio_output ||
        v.audio_focused || credits!=1 || v.shared_audio->audio.output_in_progress ||
        v.shared_audio->audio.queue.active || v.shared_audio->pending[1] || v.shared_audio->ack_failed)
        return 14;
    static const uint8_t stop[]={128,2};
    if (!guidance_message(&v,0,STOP,stop,sizeof(stop))) return 15;
    v.window=(CE_HANDLE)1;
    if (!ask183(&v,1,6) || !v.media_grant || v.output_preempted || writes) return 16;
    if (!ask183(&v,3,guidance) || v.media_grant || writes) return 17;
    rc=emit183(&v,38);
    if (rc) return 20+rc;
    if (writes!=1 || credits!=2 || bad_pcm || losses183!=1 || releases!=1 || acquires!=2 ||
        focus183!=4 || v.shared_audio->pending[1] || v.shared_audio->ack_failed) return 24;
    if (!guidance_message(&v,0,STOP,stop,sizeof(stop)) || !ask183(&v,4,3) ||
        releases!=2 || v.audio_output || v.audio_focused || writes!=1 || credits!=2) return 25;
    return 0;
}
