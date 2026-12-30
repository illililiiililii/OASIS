/* Use the product USB guidance handlers and the existing simulated CE display. */
#define I30_DEVICE_BUILD 1
#define I30_USB_GUIDANCE 1
#define CAMERA_HANDOFF161 1
#define exercise original_mic
#include "ce_mic_surface.c"
#undef exercise

static I30TrialChannels storage;
static I30Playback output;
static unsigned clock_ms, sent, losses, writes, rejected, wrong, expected_stream;
static int transport, refuse_loss;
static unsigned fresh, grants, opened, copy_phase, copied;
static uint8_t frame[10 + I30_PLAYBACK_BYTES];
static const uint8_t stop[] = {0x80, 2};

uint32_t GetTickCount(void) { return clock_ms; }
void *LocalAlloc(uint32_t flags, uint32_t bytes) { return NULL; }
void *LocalFree(void *p) { ++wrong; return p; }
void OutputDebugStringW(const CE_WCHAR *msg) {}
I30Playback *i30_playback_acquire(void)
{
    if (!fresh || camera) ++wrong;
    ++opened;
    return &output;
}
MMRESULT i30_playback_release(I30Playback *out)
{
    if (out != &output || storage.audio.output_in_progress || storage.audio.queue.active) ++wrong;
    ++rejected;
    return MMSYSERR_NOERROR;
}
MMRESULT i30_playback_write(I30Playback *out, const BYTE *pcm, DWORD n)
{
    if (camera || out != &output || n != 3840 || !out->can_submit) ++wrong;
    if (!fresh && copy_phase) {
        /* After copying and before the final permission check. An unrelated
         * driver error with the same return value is a separate control. */
        ++copied;
        if (copy_phase==8) camera=1;
        if (!!out->can_submit(out->submit_context)!=(copy_phase==9)) ++wrong;
        return MMSYSERR_ALLOCATED;
    }
    if (!out->can_submit(out->submit_context)) ++wrong;
    if (fresh && (pcm[n-2]!=0x34 || pcm[n-1]!=0x12)) ++wrong;
    ++writes;
    return MMSYSERR_NOERROR;
}
#ifdef CHECK_GAP184
static unsigned pong184_size,resume184;
static uint8_t pong184[8];
#endif
static int send161(void *context, unsigned channel, unsigned flags, const uint8_t *p, unsigned n)
{
#ifdef CHECK_GAP184
    if (resume184 && !channel && !flags && n>=4 && n<=sizeof(pong184) && p[1]==11) {
        if (pong184_size || camera || !fresh) ++wrong;
        memcpy(pong184,p,n);
        pong184[1]=12;
        pong184_size=n;
        return 1;
    }
    if (resume184 && channel==4 && !flags && n==6 && p[0]==128 && p[1]==4 &&
        p[2]==8 && p[3]==37 && p[4]==16 && p[5]==1 && !camera && fresh) {
        ++sent;
        return 1;
    }
#endif
    if (!channel && !flags && n==6 && p[1]==19 && p[3]==3 && p[5]==1) {
        if (storage.audio.output_in_progress || storage.audio.queue.active) ++wrong;
        ++losses;
        return !refuse_loss;
    }
    if (!channel && !flags && n==6 && p[1]==19 && p[3]==6 && p[5]==0 && fresh && !camera) {
        ++grants;
        return 1;
    }
    if (camera || flags || channel != (expected_stream ? 6 : 4) || n!=6 ||
        p[0]!=128 || p[1]!=4 || p[2]!=8 || p[3]!=(fresh?38:37) || p[4]!=16 || p[5]!=1) ++wrong;
    ++sent;
    return transport;
}
static int message161(Projection *v, unsigned stream, unsigned bytes)
{
    return stream ? guidance_message(v,0,DATA,frame,bytes) : audio_message(v,0,DATA,frame,bytes);
}
static int check(unsigned stream, unsigned phase)
{
    const I30SecureChannel wire = {.send=send161};
    Projection v = {.window=PROJECTION,.wire=&wire,.audio_output=&output,.audio_focused=1,
                    .shared_audio=&storage,.playback=1,.usb_audio=1,.audio_session=37,.guidance_session=37,
                    .audio_state=stream?CONFIGURED:STREAMING,.guidance_state=stream?STREAMING:CONFIGURED};
    expected_stream=stream;
    copy_phase=phase>=8 ? phase : 0;
    copied=0;
    fresh=grants=opened=0;
    memset(frame,0,sizeof(frame));
    i30_trial_channels_init(&storage);
    camera=checks=revoke_at=sent=losses=writes=rejected=wrong=clock_ms=0;
    transport=phase==5 ? -2 : phase==6 ? 0 : 1;
    refuse_loss=phase==7;
    if (!start_shared_audio(&v,stream,37)) return 1;
    unsigned bytes=stream ? 650 : sizeof(frame);
    if (message161(&v,stream,bytes-1) || sent || losses || writes || storage.pending[stream]) return 2;
    checks=0;
    /* Phase 1 loses ownership before dispatch, 2 between the two DATA checks. */
    if (phase==1 || phase==2 || phase==7) revoke_at=phase==1 ? 1 : 2;
    int ok=message161(&v,stream,bytes);
    if (ok==refuse_loss) return 3;
    if (phase==3) camera=1; /* No transport call has been made yet. */
    if (!refuse_loss) ok=pump_shared_audio(&v);
    if (phase==5 || phase==6) {
        /* A real transport error is sticky, even when numerically -2. */
        if (ok || sent!=1 || !storage.ack_failed || losses || writes || rejected || wrong) return 4;
        return 0;
    }
    if (ok==refuse_loss) return 5;
    if (!phase || phase==4 || copy_phase) {
        if (writes || sent!=1 || losses || rejected) return 6;
        if (phase==4) camera=1; /* Queued and credited but not yet presented. */
        clock_ms=20;
        if (!pump_shared_audio(&v)) return 7;
    }
    if (!phase) return writes!=1 || wrong || sent!=1 || losses || rejected ? 8 : 0;
    unsigned credited=phase==4 || copy_phase;
    if (copied!=!!copy_phase || output.can_submit || output.submit_context) return 17;
#ifdef OASIS_MEDIA_REJOIN
    if (copy_phase && v.resume_phase!=(!stream && phase==8 ? RESUME_PAUSED : RESUME_OFF)) return 18;
    if (copy_phase && !stream && phase==8 && v.paused_session!=37) return 19;
#endif
    if (wrong || camera!=(phase!=9) || sent!=credited || losses!=1 || rejected!=1 || writes ||
        v.audio_output || v.audio_focused || v.guidance_state!=CONFIGURED || v.audio_state!=CONFIGURED ||
        storage.pending[stream] || storage.audio.queue.used[stream] || storage.ack_failed ||
        storage.audio.output_in_progress || storage.audio.queue.active) return 9;
    if (refuse_loss) return 0; /* Failed transport must abort, no recovery attempted. */
    if (!(stream ? guidance_message(&v,0,STOP,stop,2) : audio_message(&v,0,STOP,stop,2))) return 10;
    camera=0;
    if (v.revoked_inflight || message161(&v,stream,bytes) || sent!=credited || writes || rejected!=1) return 11;
    /* Never synthesize PLAY. Wait for the peer to request new focus and START. */
    static const uint8_t request[]={0,18,8,1}, next[]={0x80,1,8,38,16,0};
    fresh=1;
    if (!audio_focus(&v,request,sizeof(request)) || !v.audio_focused || v.audio_output!=&output ||
        grants!=1 || opened!=1 || writes || wrong) return 12;
    if (v.output_preempted) return 20;
    if (!(stream ? guidance_message(&v,0,START,next,sizeof(next)) :
                   audio_message(&v,0,START,next,sizeof(next)))) return 13;
    for (unsigned i=10;i<bytes;i+=2) { frame[i]=0x34; frame[i+1]=0x12; }
    if (!message161(&v,stream,bytes) || !pump_shared_audio(&v) || writes) return 14;
    clock_ms+=20;
    if (!pump_shared_audio(&v) || writes!=1 || sent!=1+credited || losses!=1 ||
        storage.ack_failed || wrong || storage.pending[stream]) return 15;
    release_audio(&v);
    if (rejected!=2 || wrong || v.audio_output || v.audio_focused) return 16;
    return 0;
}
#ifdef CHECK_GAP184
/* A quiet 20ms bridge has no mixer ticket. It still uses the same WaveOut
 * lease and must preserve the media session if the camera preempts it. */
static int gap184(unsigned phase)
{
    const I30SecureChannel wire={.send=send161};
    Projection v={.window=PROJECTION,.wire=&wire,.audio_output=&output,.audio_focused=1,
                  .shared_audio=&storage,.playback=1,.usb_audio=1,.audio_session=37,.guidance_session=41,
                  .audio_state=STREAMING,.guidance_state=STREAMING};
    camera=checks=revoke_at=sent=losses=writes=rejected=wrong=clock_ms=0;
    fresh=grants=opened=copied=0;
    copy_phase=phase==1 || phase==4 ? 8 : phase==2 ? 9 : 0;
    refuse_loss=phase==4;
    i30_trial_channels_init(&storage);
    if (!start_shared_audio(&v,0,37) || !start_shared_audio(&v,1,41)) return 1;
    v.gap_end=400;
    v.gap_next=20;
    output.slots[0].dwFlags=WHDR_INQUEUE;
    if (!bridge_prompt_gap(&v,20) || writes || copied || losses || sent) return 2;
    output.slots[0].dwFlags=0;
    if (phase==3) camera=1;
    int ok=bridge_prompt_gap(&v,20);
    if (ok==refuse_loss || wrong || sent || output.can_submit || output.submit_context ||
        storage.audio.output_in_progress || storage.audio.queue.active) return 3;
    if (!phase) return writes==1 && !losses && !rejected && v.gap_next==40 ? 0 : 4;
    if (writes || losses!=1 || rejected!=1 || v.gap_end || v.audio_focused || v.audio_output ||
        copied!=!!copy_phase) return 5;
    if (phase==2 || phase==4) return v.resume_phase==RESUME_OFF ? 0 : 6;
    if (v.resume_phase!=RESUME_PAUSED || v.paused_session!=37 || !(v.revoked_inflight&1U)) return 7;
    /* Rejoining the old session still requires a fresh grant, a picture
     * and the exact echo. A restored surface alone cannot grant output. */
    static const uint8_t gain[]={0,18,8,1};
    v.state=STREAMING;
    v.granted_focus=PROJECTED;
    camera=pong184_size=0;
    fresh=resume184=1;
    if (!audio_focus(&v,gain,sizeof(gain)) || !media_barrier(&v) || pong184_size ||
        grants!=1 || opened!=1 || writes || sent) return 8;
    v.resume_picture=1;
    if (!media_barrier(&v) || !pong184_size || v.resume_phase!=RESUME_WAIT) return 9;
    pong184[3]^=1;
    media_echo(&v,pong184,pong184_size);
    if (v.resume_phase!=RESUME_WAIT || writes || sent) return 10;
    pong184[3]^=1;
    media_echo(&v,pong184,pong184_size);
    if (v.resume_phase!=RESUME_READY) return 11;
    for (unsigned i=10;i<sizeof(frame);i+=2) { frame[i]=0x34; frame[i+1]=0x12; }
    if (!message161(&v,0,sizeof(frame)) || !pump_shared_audio(&v) || writes || sent!=1) return 12;
    clock_ms+=20;
    if (!pump_shared_audio(&v) || writes!=1 || sent!=1 || losses!=1 || wrong) return 13;
    release_audio(&v);
    resume184=0;
    return rejected!=2 || v.audio_output || v.audio_focused || wrong ? 14 : 0;
}
#endif

int exercise(void)
{
#ifdef CHECK_GAP184
    for (unsigned i=0;i<5;++i) {
        int rc=gap184(i);
        if (rc) return 2000+100*i+rc;
    }
#endif
    for (int stream=1;stream>=0;--stream)
        for (unsigned phase=0;phase<10;++phase) {
            int rc=check(stream,phase);
            if (rc) return 1000*stream+100*phase+rc;
        }
    return 0;
}
