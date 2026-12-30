/* Exhaustive header occupancy for closed serial rings. */
#define OASIS_FLOW_FIXTURE94 1
#define OASIS_PROMPT92 1
#define OASIS_CARRY93 1
#define OASIS_TEST_SLOTS93 1
#define OASIS_PLAYBACK_FOUR 1
#define OASIS_COMMIT123 1
#define OASIS_PRIME125 1
#define OASIS_REFILL120 1
#include "ce_prompt92.c"

int exercise(void)
{
    const I30SecureChannel wire={.send=credit92,.audio_slots=slots};
    Projection v={.wire=&wire,.window=(CE_HANDLE)1,.audio_output=&device,.usb_audio=1,
                  .external91=1,.audio_focused=1,.guidance_state=CONFIGURED};
    static const uint8_t start[]={0x80,1,8,37,16,0};
    if (!guidance_message(&v,0,START,start,sizeof(start))) return 1;
    I30TrialChannels *c=v.shared_audio;
    c->pending[1]=1;
    c->audio.queue.used[1]=I30_MIX_BLOCK_BYTES;
    c->length[1]=c->offset[1]=640;
    v.shared_audio_due=120;
    const unsigned n=I30_PLAYBACK_SLOTS;
    device.handle=(HWAVEOUT)1;
    device.prepared=(1U<<n)-1U;
    for (unsigned next=0;next<n;++next) {
        device.cursor=next;
        unsigned last=1U<<((next+n-1)%n), two=last|(1U<<((next+n-2)%n));
        unsigned three=two|(1U<<((next+n-3)%n));
        for (unsigned used=0;used<(1U<<n);++used) {
            device.submitted_mask=used;
            for (unsigned i=0;i<n;++i)
                device.slots[i].dwFlags=WHDR_PREPARED|((used&(1U<<i)) ? WHDR_INQUEUE : 0);
#ifdef OASIS_SERIAL128
            const unsigned rotated=((used>>next)|(used<<(n-next)))&device.prepared;
            const int expected=rotated && !(rotated&1U) &&
                ((rotated|(rotated-1U))==device.prepared);
            (void)three;
#else
            const int expected=(used==last || used==two || used==three);
#endif
            if (prime125(&v,c,100)!=expected) return 2;
#ifdef OASIS_LONG152
            c->length[1]=c->guide_bytes=c->guide_size[0]=2048;
            if (prime125(&v,c,100)!=expected) return 15;
            c->length[1]=640;
            c->guide_bytes=c->guide_size[0]=0;
#endif
            device.submitted_mask=device.prepared;
            if (prime125(&v,c,100)) return 3;
            for (unsigned i=0;i<n;++i)
                if (!(used&(1U<<i))) device.slots[i].dwFlags|=WHDR_DONE;
            if (prime125(&v,c,119)!=expected) return 4;
            device.slots[next].dwFlags|=WHDR_INQUEUE;
            if (prime125(&v,c,119)) return 5;
        }
    }
    for (unsigned i=0;i<n;++i) device.slots[i].dwFlags=WHDR_PREPARED|WHDR_DONE;
    device.slots[n-2].dwFlags=WHDR_PREPARED|WHDR_INQUEUE;
    if (!prime125(&v,c,119) || prime125(&v,c,99) || prime125(&v,c,120)) return 6;
#define REJECT125(field,value,orig) do { field=value; if(prime125(&v,c,119)) return 7; field=orig; } while(0)
    REJECT125(v.busy_deadline,1,0);
    REJECT125(v.goodbye_sent,1,0);
    REJECT125(v.window,(CE_HANDLE)2,(CE_HANDLE)1);
    REJECT125(v.output_preempted,1,0);
    REJECT125(v.audio_focused,0,1);
    REJECT125(v.guidance_session,38,37);
    REJECT125(c->length[1],2048,640);
    REJECT125(c->offset[1],638,640);
    REJECT125(c->pending[1],2,1);
    REJECT125(c->pending[0],1,0);
    REJECT125(c->ack_failed,1,0);
    REJECT125(c->audio.resampler.phase,1,0);
    REJECT125(device.submitted_mask,0,device.prepared);
#ifdef OASIS_LONG152
    c->length[1]=c->guide_bytes=c->guide_size[0]=2048;
    for (unsigned k=0;k<2052;++k) {
        c->offset[1]=k;
        if (prime125(&v,c,119)!=(k>0 && k<=2048 && !(k&1))) return 16;
    }
    c->offset[1]=1920;
    REJECT125(c->guide_head,PROMPT_DEPTH59,0);
    REJECT125(c->guide_size[0],512,2048);
    REJECT125(c->guide_bytes,2046,2048);
    REJECT125(c->audio.resampler.phase,1,0);
    REJECT125(c->pending[1],2,1);
    REJECT125(c->audio.queue.used[1],0,I30_MIX_BLOCK_BYTES);
    REJECT125(v.audio_focused,0,1);
    REJECT125(v.output_preempted,1,0);
#ifdef OASIS_SLICE154
    c->audio.queue.used[1]=0;
    for (unsigned k=0;k<2052;++k) {
        c->offset[1]=k;
        if (slice154(&v,c)!=(k>1408 && k<2048 && !(k&1))) return 18;
    }
    c->offset[1]=1920;
#define BLOCK154(x,b,a) do { (x)=(b); if (slice154(&v,c)) return 19; (x)=(a); } while(0)
    BLOCK154(c->ack_failed,1,0);
    BLOCK154(c->audio.queue.used[1],2,0);
    BLOCK154(c->guide_bytes,640,2048);
    BLOCK154(c->audio.resampler.phase,1,0);
    BLOCK154(v.audio_focused,0,1);
    BLOCK154(v.output_preempted,1,0);
    BLOCK154(v.goodbye_sent,1,0);
    BLOCK154(c->pending[1],2,1);
    BLOCK154(c->audio.output_in_progress,1,0);
    BLOCK154(c->tail_armed,1,0);
#undef BLOCK154
    c->audio.queue.used[1]=I30_MIX_BLOCK_BYTES;
#endif
    c->length[1]=c->offset[1]=640;
    c->guide_bytes=c->guide_size[0]=0;
#endif
#ifdef OASIS_FAIR144
    if (!prime125(&v,c,119)) return 8;
    v.state=STREAMING;
    v.granted_focus=PROJECTED;
    v.busy_deadline=350;
    v.shared_audio_time=100;
    v.shared_audio_tick=0xfffffff8U;
    for (unsigned i=0;i<n;++i) device.slots[i].dwFlags=WHDR_PREPARED|WHDR_INQUEUE;
    for (unsigned i=0;i<n;++i) {
        device.cursor=i;
#ifdef OASIS_RECYCLE147
        device.recycled=0;
        if (defer_present144(&v,0)) return 13;
        device.recycled=1;
#endif
        for (unsigned dt=0;dt<=251;++dt)
            if (defer_present144(&v,v.shared_audio_tick+dt)!=(dt<20)) return 9;
        for (unsigned j=0;j<n;++j) {
            device.slots[j].dwFlags=WHDR_DONE|WHDR_PREPARED;
            if (defer_present144(&v,0)) return 10;
            device.slots[j].dwFlags|=WHDR_INQUEUE;
            if (defer_present144(&v,0)) return 11;
            device.slots[j].dwFlags=WHDR_PREPARED|WHDR_INQUEUE;
        }
    }
#define NO144(field,value,orig) do { field=value; if(defer_present144(&v,0)) return 12; field=orig; } while (0)
    NO144(v.output_preempted,1,0);
    NO144(v.busy_deadline,359,350);
    NO144(v.audio_focused,0,1);
    NO144(v.granted_focus,NATIVE,PROJECTED);
    NO144(v.guidance_session,38,37);
    NO144(v.window,(CE_HANDLE)2,(CE_HANDLE)1);
    NO144(v.close_pending,1,0);
    NO144(v.goodbye_sent,1,0);
    NO144(v.revoked_inflight,2,0);
    NO144(c->length[1],2048,640);
    NO144(c->pending[1],2,1);
    NO144(c->pending[0],1,0);
    NO144(c->ack_failed,1,0);
    NO144(device.submitted_mask,0,device.prepared);
#ifdef OASIS_LOOK149
    v.busy_deadline=0;
    v.shared_audio_due=120;
    for (unsigned dt=0;dt<=251;++dt)
        if (defer_present144(&v,v.shared_audio_tick+dt)!=(dt>=16 && dt<=20)) return 14;
    v.shared_audio_due=109;
    NO144(device.recycled,0,1);
    NO144(v.close_pending,1,0);
    NO144(c->ack_failed,1,0);
    NO144(c->length[1],2048,640);
    NO144(v.window,(CE_HANDLE)2,(CE_HANDLE)1);
    NO144(v.granted_focus,NATIVE,PROJECTED);
    NO144(v.audio_focused,0,1);
    NO144(v.goodbye_sent,1,0);
    NO144(v.output_preempted,1,0);
#endif
    return writes || credits || !defer_present144(&v,0);
#else
    return writes || credits || !prime125(&v,c,119);
#endif
}
