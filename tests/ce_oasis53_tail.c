/* Frame arrival order only. Stock preemption must not grant input or media. */
#define OASIS_OWNER54 1
#define I30_RETURN15_CASES 1
#define I30_RETURN15_TRIAL 1
#define I30_GUIDANCE_TRIAL 1
#define I30_FIELD_DIAGNOSTICS 1
#define OASIS_MEDIA_BURST 1
#define OASIS_MEDIA_REJOIN 1
#define exercise original_exercise
#include "ce_audio_preemption.c"
#undef exercise

static unsigned credits[2];

static int record53(void *ctx, unsigned ch, unsigned flags, const uint8_t *m, unsigned n)
{
    if (ch == VIDEO_CHANNEL && !flags && n == 6 && m[0] == 128 && m[1] == 4) {
        if (m[2] != 8 || (m[3] != 9 && m[3] != 11) || m[4] != 16 || m[5] != 1)
            return 0;
        ++credits[m[3] == 11];
        return 1;
    }
    return focus15_send(ctx, ch, flags, m, n);
}

int exercise(void)
{
    unsigned grants = 0;
    const I30SecureChannel wire = {.context=&grants, .send=record53};
    uint8_t start[] = {128,1,8,11,16,0}, stop[] = {128,2}, packet[11] = {0};
    I30FieldDiag diag = {0};
    for (unsigned run=0; run<6; ++run) {
        unsigned tail = run == 5 ? 7 : run;
        credits[0] = credits[1] = 0;
        Projection v = {.wire=&wire, .window=(CE_HANDLE)2, .state=STREAMING,
            .requested_focus=PROJECTED, .granted_focus=PROJECTED, .session=9,
            .decoder=(I30Video *)1, .rendered=1, .frames_presented=37, .diag=&diag,
            .video_stopped=(CE_HANDLE)3, .input_picture=1, .resume_phase=RESUME_READY, .resume_picture=1};
        if (!update_focus(&wire,&v,1) || v.granted_focus!=NATIVE) return 1;
        for (unsigned i=0; i<tail; ++i) {
            if (!media(&wire,&v,DATA,packet,sizeof(packet))) return 2;
            if (v.input_picture || v.frames_presented!=37 || v.resume_picture || v.mic_frame_ready) return 3;
        }
        if (credits[0]!=tail || credits[1]) return 4;
        if (!media(&wire,&v,STOP,stop,sizeof(stop)) || v.state!=CONFIGURED ||
            v.decoder || !v.await_restart_picture || v.resume_picture) return 5;
        if (media(&wire,&v,DATA,packet,sizeof(packet)) || credits[0]!=tail) return 6;
        v.window=(CE_HANDLE)1;
        if (!update_focus(&wire,&v,1) || v.granted_focus!=PROJECTED) return 7;
        if (!media(&wire,&v,START,start,sizeof(start)) || v.session!=11 ||
            !v.await_restart_picture || v.input_picture || v.resume_picture) return 8;
        if (!media(&wire,&v,DATA,packet,sizeof(packet)) || credits[1]!=1 ||
            !v.input_picture || v.frames_presented!=38 || v.await_restart_picture || !v.resume_picture ||
            !v.mic_frame_ready) return 9;
        reset_video(&v);
    }
    return decoder_closes==12 ? 0 : 10;
}
