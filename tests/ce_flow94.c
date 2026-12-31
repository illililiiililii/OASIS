/* Synthetic 16 kHz mono producer independent of receiver pacing. */
#define OASIS_FLOW_FIXTURE94 1
#define OASIS_PROMPT92 1
#define OASIS_CARRY93 1
#define OASIS_TEST_SLOTS93 1
#define OASIS_PLAYBACK_FOUR 1
#ifdef FRESH100
static unsigned fresh_ramp100;
#endif
#include "ce_prompt92.c"

static unsigned waited,delays,longest,last_lag,serviced;
#ifdef WAKE94
_Static_assert(WAKE94>=4 && WAKE94<=64,"test poll delay");
#else
#define WAKE94 4
#endif
static unsigned bad_sleep,inject;
#ifdef TRACE95
static unsigned primed95,long_poll95;
#endif
void Sleep(uint32_t ms)
{
    if (ms!=4) ++bad_sleep;
    /* An artificial device poll can resume late, never earlier than requested. */
    now+=WAKE94;
    waited+=WAKE94;
}
#ifdef OASIS_RETURNED96
static unsigned resumed96;
#ifdef OASIS_BOTH97
static unsigned second97,first_try97;
static const WAVEHDR *first_head97;
#endif
#endif
static int service94(void *opaque)
{
    Projection *v=opaque;
#ifdef OASIS_RETURNED96
    if (v->returned96) {
#ifdef OASIS_BOTH97
        if (v->second_completion97) {
            if (v->second_completion97!=1 || !first_head97 ||
                first_head97!=v->returned96 || writes!=first_try97) return 0;
            first_head97=NULL;
            ++second97;
        } else {
            first_head97=v->returned96;
            first_try97=writes;
            ++resumed96;
        }
#else
        ++resumed96;
#endif
        /* The test's serial clock is independent of the DUT header checks. */
        if (v->priming95 || !v->busy_deadline || v->waiting_header95 || !waited ||
            now<end93 || !end93 || !v->shared_audio || v->shared_audio->pending[1]!=8 ||
            v->shared_audio->audio.queue.used[1]!=I30_MIX_BLOCK_BYTES) return 0;
        for (unsigned i=0;i<I30_PLAYBACK_SLOTS;++i)
            if (free93[i]>now || (device.slots[i].dwFlags&(WHDR_DONE|WHDR_PREPARED|WHDR_INQUEUE))!=
                                  (WHDR_DONE|WHDR_PREPARED)) return 0;
        return poll92(v);
    }
#endif
#ifdef OASIS_PRIME95
    if (v->priming95) {
#ifdef TRACE95
        ++primed95;
#endif
        if (!prime_prompt96(v,v->shared_audio,v->shared_audio_time+(uint32_t)(now-v->shared_audio_tick)))
            return 0;
        return poll92(v);
    }
#endif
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
#ifdef OASIS_PRIME95
#ifdef OASIS_RING95
#ifdef OASIS_START96
static int check_start96(Projection *original)
{
    Projection v=*original;
    I30TrialChannels c=*v.shared_audio;
    I30Playback out=*v.audio_output;
    v.shared_audio=&c;
    v.audio_output=&out;
    c.pending[1]=1;
    c.audio.queue.used[1]=I30_MIX_BLOCK_BYTES;
    out.handle=(HWAVEOUT)1;
    out.prepared=15;
    for (unsigned i=0;i<4;++i) out.slots[i].dwFlags=WHDR_PREPARED;
    if (!start_prompt96(&v,&c)) return 61;
#define NO_START96(field,value,reset) do { field=(value); if (start_prompt96(&v,&c)) return 62; field=(reset); } while (0)
    for (unsigned i=0;i<4;++i) {
        NO_START96(out.slots[i].dwFlags,WHDR_INQUEUE|WHDR_PREPARED,WHDR_PREPARED);
        NO_START96(out.slots[i].dwFlags,WHDR_DONE,WHDR_PREPARED);
        out.slots[i].dwFlags|=WHDR_DONE;
    }
    NO_START96(v.shared_audio_due,10,0);
    NO_START96(v.busy_deadline,10,0);
    NO_START96(v.audio_focused,0,1);
    NO_START96(v.guidance_session,38,37);
    NO_START96(v.window,(CE_HANDLE)2,(CE_HANDLE)1);
    NO_START96(v.waiting_header95,&out.slots[1],NULL);
    NO_START96(v.goodbye_sent,1,0);
    NO_START96(v.output_preempted,1,0);
    NO_START96(out.prepared,14,15);
    NO_START96(out.closing,1,0);
    NO_START96(out.reset_done,1,0);
    NO_START96(out.cursor,4,0);
    NO_START96(c.ack_failed,1,0);
    NO_START96(c.audio.output_in_progress,1,0);
    NO_START96(c.audio.output_blocked,1,0);
    NO_START96(c.pending[0],1,0);
    NO_START96(c.pending[1],2,1);
    NO_START96(c.tail_armed,1,0);
    NO_START96(c.audio.queue.used[1],I30_MIX_BLOCK_BYTES-4,I30_MIX_BLOCK_BYTES);
#undef NO_START96
    if (!start_prompt96(&v,&c) || credits || writes || playback_attempts) return 63;
#ifdef OASIS_AHEAD96
    v.shared_audio_due=340;
    c.pending[1]=8;
    for (unsigned i=0;i<4;++i) {
        out.cursor=i;
        for (unsigned j=0;j<4;++j)
            out.slots[(i+j)%4].dwFlags=WHDR_PREPARED|(j>=2 ? WHDR_INQUEUE : WHDR_DONE);
        if (!prime_prompt96(&v,&c,312) || prime_prompt96(&v,&c,299) ||
            !prime_prompt96(&v,&c,300) || prime_prompt96(&v,&c,340)) return 64;
        for (unsigned j=0;j<4;++j) {
            const unsigned saved=out.slots[j].dwFlags;
            out.slots[j].dwFlags=WHDR_PREPARED|WHDR_DONE|WHDR_INQUEUE;
            if (prime_prompt96(&v,&c,312)) return 65;
            out.slots[j].dwFlags=saved;
        }
        c.pending[1]=7;
        if (prime_prompt96(&v,&c,312)) return 66;
        c.pending[1]=8;
        v.busy_deadline=420;
        if (prime_prompt96(&v,&c,312)) return 67;
#ifdef OASIS_RETURNED96
        const WAVEHDR *head=&out.slots[i];
        v.shared_audio_time=360;
        v.shared_audio_tick=860;
        v.shared_audio_due=361;
        if (returned_pair96(&v,&c,head,340,420,860)) return 69;
        out.slots[(i+2)%4].dwFlags=WHDR_PREPARED|WHDR_DONE;
        if (returned_pair96(&v,&c,head,340,420,860)) return 70;
        out.slots[(i+3)%4].dwFlags=WHDR_PREPARED|WHDR_DONE;
        if (!returned_pair96(&v,&c,head,340,420,860) ||
            returned_pair96(&v,&c,head,340,420,920) ||
            returned_pair96(&v,&c,head,361,420,860) ||
            returned_pair96(&v,&c,head,340,421,860) ||
            returned_pair96(&v,&c,&out.slots[(i+1)%4],340,420,860)) return 71;
#define NO_RETURN96(field,value,reset) do { field=(value); \
    if (returned_pair96(&v,&c,head,340,420,860)) return 72; field=(reset); } while(0)
        for (unsigned j=0;j<4;++j) {
            NO_RETURN96(out.slots[j].dwFlags,WHDR_PREPARED|WHDR_INQUEUE|WHDR_DONE,WHDR_PREPARED|WHDR_DONE);
            NO_RETURN96(out.slots[j].dwFlags,WHDR_DONE,WHDR_PREPARED|WHDR_DONE);
        }
        NO_RETURN96(out.closing,1,0);
        NO_RETURN96(v.audio_focused,0,1);
        NO_RETURN96(v.output_preempted,1,0);
        NO_RETURN96(v.waiting_header95,head,NULL);
        NO_RETURN96(v.returned96,head,NULL);
        NO_RETURN96(v.priming95,1,0);
        NO_RETURN96(v.window,(CE_HANDLE)2,(CE_HANDLE)1);
        NO_RETURN96(v.guidance_session,38,37);
        NO_RETURN96(v.shared_audio_due,380,361);
        NO_RETURN96(c.pending[1],7,8);
        NO_RETURN96(c.pending[0],1,0);
        NO_RETURN96(c.ack_failed,1,0);
        NO_RETURN96(c.tail_armed,1,0);
        NO_RETURN96(c.audio.queue.used[1],I30_MIX_BLOCK_BYTES-4,I30_MIX_BLOCK_BYTES);
#undef NO_RETURN96
        v.shared_audio_due=340;
#endif
        v.busy_deadline=0;
    }
#endif
    return 0;
}
#endif
static int check_wait95(Projection *original)
{
    Projection v=*original;
    I30TrialChannels copy=*v.shared_audio;
    I30Playback out=*v.audio_output;
    v.shared_audio=&copy;
    v.audio_output=&out;
    v.shared_audio_due=1;
    copy.audio.queue.used[1]=I30_MIX_BLOCK_BYTES;
    out.handle=(HWAVEOUT)1;
    out.prepared=15;
    out.cursor=2;
    for (unsigned i=0;i<4;++i) out.slots[i].dwFlags=WHDR_PREPARED|WHDR_INQUEUE;
    uint32_t before=now;
    now+=20U;
    if (!pump_shared_audio(&v) || v.busy_deadline!=270 || v.shared_audio_due!=1 ||
        v.waiting_header95!=&out.slots[2] || !v.waited_header95 || copy.audio.queue.active ||
        copy.pending[1]!=8 || copy.audio.queue.used[1]!=I30_MIX_BLOCK_BYTES ||
        playback_attempts || credits || writes) return 51;
    v.waited95=1;
    if (pressure95(&v)!=L'H' || !same_header95(&v,prompt_header95(&v,&copy))) return 52;
    now+=249;
    if (!pump_shared_audio(&v) || v.busy_deadline!=270 || playback_attempts || credits || writes) return 53;
    v.window=(CE_HANDLE)2;
    if (same_header95(&v,prompt_header95(&v,&copy))) return 54;
    v.window=(CE_HANDLE)1;
    ++v.guidance_session;
    ++copy.audio.session[1];
    if (same_header95(&v,prompt_header95(&v,&copy))) return 55;
    --v.guidance_session;
    --copy.audio.session[1];
    out.cursor=1;
    if (same_header95(&v,prompt_header95(&v,&copy))) return 56;
    out.cursor=2;
    copy.pending[1]=6;
    if (prompt_header95(&v,&copy)) return 57;
#ifdef OASIS_DRAIN96
    /* A shallow queue never qualifies for priming or early submission. */
    v.waiting_header95=NULL;
    for (unsigned depth=1;depth<=6;++depth) {
        copy.pending[1]=depth;
        if (!draining_busy96(&v,&copy) || prompt_header95(&v,&copy)) return 73;
        out.slots[2].dwFlags=WHDR_DONE|WHDR_PREPARED;
        if (draining_busy96(&v,&copy)) return 74;
        out.slots[2].dwFlags=WHDR_PREPARED|WHDR_INQUEUE;
    }
#define NO_DRAIN96(field,value,reset) do { field=(value); \
    if (draining_busy96(&v,&copy)) return 75; field=(reset); } while(0)
    NO_DRAIN96(out.closing,1,0);
    NO_DRAIN96(out.prepared,14,15);
    NO_DRAIN96(copy.pending[0],1,0);
    NO_DRAIN96(copy.pending[1],0,6);
    NO_DRAIN96(copy.pending[1],7,6);
    NO_DRAIN96(copy.ack_failed,1,0);
    NO_DRAIN96(copy.audio.output_in_progress,1,0);
    NO_DRAIN96(copy.audio.queue.used[1],0,I30_MIX_BLOCK_BYTES);
    NO_DRAIN96(v.guidance_session,38,37);
    NO_DRAIN96(v.window,(CE_HANDLE)2,(CE_HANDLE)1);
    NO_DRAIN96(v.audio_focused,0,1);
    NO_DRAIN96(v.waiting_header95,&out.slots[2],NULL);
    NO_DRAIN96(v.returned96,&out.slots[2],NULL);
    NO_DRAIN96(v.priming95,1,0);
    NO_DRAIN96(v.output_preempted,1,0);
#undef NO_DRAIN96
    v.waiting_header95=&out.slots[2];
#endif
    copy.pending[1]=8;
    stop_shared_audio(&v,2U);
    if (v.waiting_header95 || v.waited_header95 || v.busy_deadline || copy.pending[1] ||
        playback_attempts || credits || writes) return 58;
    now=before;
    return 0;
}
#endif
static int check_stage95(Projection *original)
{
    Projection v=*original;
    I30TrialChannels copy=*v.shared_audio;
    I30Playback out=*v.audio_output;
    v.shared_audio=&copy;
    v.audio_output=&out;
    v.shared_audio_due=315;
    copy.audio.queue.used[1]=I30_MIX_BLOCK_BYTES;
    out.handle=(HWAVEOUT)1;
    out.prepared=15;
    for (unsigned i=0;i<4;++i)
        out.slots[i].dwFlags=WHDR_PREPARED|WHDR_DONE;
    for (unsigned cursor=0;cursor<4;++cursor) {
        out.cursor=cursor;
        const unsigned tail=(cursor+3)%4,prior=(cursor+2)%4;
        if (stage95(&v,&copy,300)) return 42;
        out.slots[tail].dwFlags=WHDR_PREPARED|WHDR_INQUEUE;
        if (!stage95(&v,&copy,300) || stage95(&v,&copy,294) || stage95(&v,&copy,315)) return 43;
        out.slots[prior].dwFlags=WHDR_PREPARED|WHDR_INQUEUE;
        if (!stage95(&v,&copy,295)) return 44;
#define BLOCKED95(field,value,reset) do { field=(value); if (stage95(&v,&copy,300)) return 45; field=(reset); } while (0)
        BLOCKED95(out.slots[cursor].dwFlags,WHDR_PREPARED,WHDR_PREPARED|WHDR_DONE);
        BLOCKED95(out.slots[(cursor+1)%4].dwFlags,WHDR_PREPARED|WHDR_INQUEUE,WHDR_PREPARED|WHDR_DONE);
        BLOCKED95(out.slots[tail].dwFlags,WHDR_INQUEUE|WHDR_DONE|WHDR_PREPARED,WHDR_INQUEUE|WHDR_PREPARED);
        BLOCKED95(out.prepared,14,15);
        BLOCKED95(out.closing,1,0);
        BLOCKED95(out.reset_done,1,0);
        BLOCKED95(v.audio_focused,0,1);
        BLOCKED95(v.goodbye_sent,1,0);
        BLOCKED95(v.busy_deadline,315,0);
        BLOCKED95(v.output_preempted,1,0);
        BLOCKED95(v.guidance_session,38,37);
        BLOCKED95(copy.tail_armed,1,0);
        BLOCKED95(copy.pending[0],1,0);
        BLOCKED95(copy.pending[1],7,8);
        BLOCKED95(copy.ack_failed,1,0);
        BLOCKED95(copy.audio.output_in_progress,1,0);
        BLOCKED95(copy.audio.output_blocked,1,0);
        BLOCKED95(copy.audio.queue.used[1],I30_MIX_BLOCK_BYTES-4,I30_MIX_BLOCK_BYTES);
#undef BLOCKED95
        if (!stage95(&v,&copy,300)) return 46;
        out.slots[prior].dwFlags=out.slots[tail].dwFlags=WHDR_PREPARED|WHDR_DONE;
    }
    return 0;
}
#endif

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
#ifdef OASIS_PRIME95
#ifdef OASIS_RING95
#ifdef OASIS_START96
    int first=check_start96(&v);
    if (first) return first;
#endif
    int wait=check_wait95(&v);
    if (wait) return wait;
#endif
    int stage=check_stage95(&v);
    if (stage) return stage;
#endif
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

#ifdef VIDEO101
/* Production packet routing and credit code, existing synthetic decoder.
 * Distinct payload markers, no H.264 playback or actual screen claim. */
static int video101(Projection *v,unsigned ordinal)
{
    uint8_t packet[11]={0};
    packet[10]=(uint8_t)ordinal;
    uint8_t *data=packet;
    unsigned length=sizeof(packet);
#ifdef DEPTH140
    /* Startup NAL order for the newer routing gate. Synthetic markers,
     * not a decodable picture. Keep later one-byte markers unchanged. */
    uint8_t startup[25]={[12]=1,0x67,0x80,0,0,1,0x68,0x80,0,0,1,0x65,1};
    if (ordinal==1) { data=startup; length=sizeof(startup); }
#endif
    unsigned before=writes,already=credits;
    if (!v->rendered || v->state!=STREAMING || v->session!=71 ||
        v->granted_focus!=PROJECTED || v->frames_presented!=ordinal-1 ||
        video_acks101!=ordinal-1 || v->decoder!=(I30Video *)1 ||
        !paint_packet(v->wire,v,DATA,data,length) ||
        video_acks101!=ordinal || v->frames_presented!=ordinal ||
        !v->resume_picture || !v->input_picture || before!=writes || already!=credits)
        return 0;
    return 1;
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
#ifdef VIDEO101
    v.state=STREAMING;
    v.session=71;
    v.granted_focus=PROJECTED;
    v.decoder=(I30Video *)1;
    v.rendered=1;
    if (!video101(&v,1)) return 113;
#endif
#ifdef FRESH100
    v.playback=1;
#endif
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
#if defined(REJECT94) || defined(HOLD95)
        if (!inject && prompt_status92(&v,0,DATA,sizeof(message))==6) {
#ifdef TRACE95
            volatile uint32_t *state=(volatile uint32_t *)0x10a100;
            state[0]=now; state[1]=v.shared_audio_time; state[2]=v.shared_audio_due;
            state[3]=v.shared_audio->audio.queue.used[1]; state[4]=v.shared_audio->pending[1];
            state[5]=writes; state[6]=device.cursor; state[7]=end93;
            for (unsigned k=0;k<I30_PLAYBACK_SLOTS;++k) {
                state[8+k]=device.slots[k].dwFlags;
                state[8+I30_PLAYBACK_SLOTS+k]=free93[k];
            }
#endif
            inject=1;
#ifdef REJECT94
            busy_writes=REJECT94;
#endif
        }
#endif
        const unsigned before=now;
#ifdef TRACE95
        const unsigned old_prime=primed95,old_service=serviced;
#ifdef OASIS_RETURNED96
        const unsigned old_resumed=resumed96;
#ifdef OASIS_BOTH97
        const unsigned old_second=second97;
        first_head97=NULL;
#endif
#endif
#endif
        if (!room(&v)) return 3;
#ifdef TRACE95
        unsigned calls=serviced-old_service+primed95-old_prime;
#ifdef OASIS_RETURNED96
        if (resumed96-old_resumed>1 || (resumed96>old_resumed &&
            (serviced==old_service || primed95==old_prime))) return 68;
        calls+=resumed96-old_resumed;
#ifdef OASIS_BOTH97
        if (second97-old_second>resumed96-old_resumed || v.second_completion97) return 73;
        calls+=second97-old_second;
#endif
#endif
        if (calls>long_poll95) long_poll95=calls;
        if (calls>21 || primed95-old_prime>1) return 41;
#endif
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
#ifdef DEPTH140
    _Static_assert(I30_PLAYBACK_SLOTS==DEPTH140,"observer depth");
    ((volatile uint32_t *)0x10a050)[0]=busy_writes;
#endif
    result92(&v);
    volatile uint32_t *r=(volatile uint32_t *)0x10a000;
    r[9]=delays; r[10]=waited; r[11]=longest; r[12]=last_lag;
#ifdef TRACE95
    r[13]=primed95; r[14]=long_poll95;
#ifdef OASIS_RETURNED96
    r[15]=resumed96;
#ifdef OASIS_BOTH97
    r[16]=second97;
#endif
#endif
#endif
#ifdef OASIS_RETIRE100
    if (submitted!=40) {
        unsigned old_writes=writes,old_credits=credits,old_releases=releases;
        if (submitted!=13 || old_credits!=5 || old_writes!=17 || loss92) return 100;
#define REFUSE100() retire_pressure100(&v,0,DATA,message,sizeof(message))
#define HOLD100(field,value,restore) do { field=(value); if(REFUSE100())return 101; field=(restore); } while(0)
        HOLD100(v.window,(CE_HANDLE)2,(CE_HANDLE)1);
        HOLD100(v.audio_focused,0,1);
        HOLD100(v.guidance_session,38,37);
        HOLD100(v.media_grant,1,0);
        HOLD100(v.restore_focus,1,0);
        HOLD100(v.close_pending,1,0);
        HOLD100(v.goodbye_sent,1,0);
        HOLD100(v.shared_audio->ack_failed,1,0);
        HOLD100(v.shared_audio->audio.output_in_progress,1,0);
        HOLD100(v.shared_audio->pending[1],7,8);
        HOLD100(v.waited95,0,1);
        HOLD100(v.output_preempted,1,0);
        for (unsigned i=0;i<I30_PLAYBACK_SLOTS;++i) {
            unsigned flags=device.slots[i].dwFlags;
            HOLD100(device.slots[i].dwFlags,WHDR_INQUEUE|WHDR_PREPARED,flags);
        }
        if (retire_pressure100(&v,CONTROL,DATA,message,sizeof(message)) ||
            retire_pressure100(&v,0,STOP,message,sizeof(message)) ||
            retire_pressure100(&v,0,DATA,message+1,sizeof(message)-2) ||
            retire_pressure100(&v,0,DATA,message,11) ||
            loss92 || releases!=old_releases || credits!=old_credits || writes!=old_writes ||
            v.shared_audio->guide_bytes!=16384 || !v.audio_focused) return 102;
#ifdef FAIL_CLOSE100
        fail_wave_release=1;
#endif
        int handled=REFUSE100();
#if defined(FAIL_CLOSE100) || defined(FAIL_FOCUS100)
        if (handled) return 103;
#else
        if (!handled) return 104;
#endif
        if (REFUSE100() || loss92!=1 || v.audio_focused || v.audio_output ||
            v.guidance_state!=CONFIGURED || v.shared_audio->pending[1] || v.shared_audio->guide_bytes ||
            releases!=old_releases+1 || writes!=old_writes || credits!=old_credits ||
            v.shared_audio->audio.queue.used[1] || v.busy_deadline) return 105;
#ifdef VIDEO101
        if (!video101(&v,2)) return 114;
#endif
        /* No stale DATA after retirement. Remote STOP is still accepted. */
        if (packet92(&v) || credits!=old_credits || writes!=old_writes) return 106;
    }
#endif
    if (!guidance_message(&v,0,STOP,stop,sizeof(stop)) || v.shared_audio->pending[1]) return 10;
#ifdef FRESH100
    /* Separate bounded fault. All refused writes must have actually occurred,
     * never truncate a longer fault to make the new session work. */
#ifdef FINITE164
#if !defined(VIDEO101) || !defined(OASIS_SLICE154) || WAKE94!=48 || DEPTH140!=10 || REJECT94<20 || REJECT94>22
#error Only finite recovery boundary checks
#endif
    if (submitted!=13 || writes!=17 || credits!=5 || busy_writes!=REJECT94-5 || loss92!=1 ||
#elif defined(PERSIST163)
#if !defined(VIDEO101) || !defined(OASIS_SLICE154) || REJECT94!=99 || WAKE94!=48 || DEPTH140!=10
#error Only the persistent ten-slot failure
#endif
    if (submitted!=13 || writes!=17 || credits!=5 || busy_writes!=94 || loss92!=1 ||
#else
    if (submitted!=13 || writes!=17 || credits!=5 || busy_writes || loss92!=1 ||
#endif
        answers100 || credits100 || v.audio_focused || v.audio_output) return 107;
    static const uint8_t request[]={0,18,8,3},next[]={0x80,1,8,38,16,0};
    requested100=1;
    if (!audio_focus(&v,request,sizeof(request)) || !v.audio_focused ||
        answers100!=1 || !v.audio_output || v.audio_output!=&device || acquires!=1 ||
        credits100 || credits!=5 || writes!=17 || v.guidance_state!=CONFIGURED) return 108;
#ifdef VIDEO101
    if (!video101(&v,3)) return 115;
#endif
    if (!guidance_message(&v,0,START,next,sizeof(next)) || v.guidance_session!=38 ||
        v.shared_audio->pending[1] || v.shared_audio->guide_bytes || writes!=17) return 109;
    /* A fresh 20ms block with a different ramp from the discarded queue. */
    fresh_ramp100=1;
    for (unsigned i=0;i<320;++i) {
        unsigned x=12000U+i;
        message[10+2*i]=(uint8_t)x;
        message[11+2*i]=(uint8_t)(x>>8);
    }
    if (!guidance_message(&v,0,DATA,message,650) || credits!=5 || writes!=17) return 110;
#ifdef FINITE164
#include "ce_finite164.h"
#elif defined(PERSIST163)
    /* Keep all unspent rejections, including during a second peer request.
     * Poll the real handler. Never manufacture an ACK or reset the deadline. */
    unsigned start163=now, first163=0;
    for (unsigned i=0;i<32 && v.audio_focused;++i) {
        now+=16;
        unsigned previous=busy_writes;
        if (!pump_shared_audio(&v) || !busy_writes || previous-busy_writes>1 ||
            writes!=17 || credits!=5 || credits100 || bad_pcm || busy93 ||
            v.shared_audio->ack_failed || v.goodbye_sent) return 163;
        if (!first163 && previous!=busy_writes) first163=now;
        if (v.audio_focused && first163 &&
            v.busy_deadline!=v.shared_audio_time+250U-(now-first163)) return 164;
        if (i==8 && (!v.audio_focused || !first163 || !video101(&v,4))) return 165;
    }
    if (loss92!=2 || !first163 || now-first163<250 || now-first163>=266 ||
        v.audio_focused || v.audio_output || v.guidance_state!=CONFIGURED ||
        v.shared_audio->pending[1] || v.shared_audio->guide_bytes || v.busy_deadline ||
        v.shared_audio->audio.queue.used[1] || releases!=2 || credits100) return 166;
    if (!guidance_message(&v,0,STOP,stop,sizeof(stop)) || !video101(&v,5)) return 167;
    volatile uint32_t *trace163=(volatile uint32_t *)0x10a300;
    trace163[0]=now-start163; trace163[1]=now-first163; trace163[2]=busy_writes;
    trace163[3]=loss92; trace163[4]=releases; trace163[5]=video_acks101;
    trace163[6]=credits100; trace163[7]=writes;
#ifdef EXHAUST011
#include "ce_exhaust011.h"
#endif
#else
    for (unsigned i=0;i<4 && writes==17;++i) {
        now+=16;
        if (!pump_shared_audio(&v)) return 111;
    }
    if (writes!=18 || credits!=5 || credits100!=1 || bad_pcm || busy93 ||
        v.shared_audio->pending[1] || v.shared_audio->guide_bytes || loss92!=1 ||
        !guidance_message(&v,0,STOP,stop,sizeof(stop))) return 112;
#ifdef VIDEO101
    if (!video101(&v,4)) return 116;
    uint8_t data101[11]={0};
    if (paint_packet(v.wire,&v,DATA,data101,10) || v.frames_presented!=4 ||
        video_acks101!=4) return 117;
    data101[10]=5;
    video_deny101=1;
    if (paint_packet(v.wire,&v,DATA,data101,11) || video_acks101!=4 ||
        v.frames_presented!=5 || credits!=5 || credits100!=1 || loss92!=1) return 118;
#endif
#endif
#endif
    return 0;
}
