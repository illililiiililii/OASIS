/* Replay event order only. No guest clock modification, no USB shortcuts. */
#define I30_RETURN15_CASES 1
#define I30_RETURN15_TRIAL 1
#define I30_GUIDANCE_TRIAL 1
#define I30_FIELD_DIAGNOSTICS 1
#define OASIS_MEDIA_BURST 1
#define OASIS_MEDIA_REJOIN 1
#define OASIS_DRAIN_TRIAL 1
#define exercise old_exercise
#include "ce_audio_preemption.c"
#undef exercise

int exercise(void)
{
    unsigned grants=0;
    const I30SecureChannel wire={.context=&grants,.send=focus15_send};
    uint8_t stop[]={0x80,2};
    uint8_t start[]={0x80,1,8,11,16,0};
    uint8_t native[]={0x80,8,16,NATIVE};
    for (unsigned i=0;i<5;++i) {
        grants=0;
        now=0xffffff00U;
        Projection v={.wire=&wire,.window=(CE_HANDLE)2,.state=STREAMING,
            .requested_focus=PROJECTED,.granted_focus=PROJECTED,.usb_audio=1,
            .audio_state=CONFIGURED,.revoked_inflight=1,.audio_session=9,
            .paused_session=9,.resume_phase=RESUME_PAUSED};
        if (!update_focus(&wire,&v,1) || v.granted_focus!=NATIVE) return 1;
        v.window=(CE_HANDLE)1;
        if (!update_focus(&wire,&v,1) || grants || !v.withholding) return 2;
        now+=1000;
        if (i==1) {
            if (!media(&wire,&v,FOCUS,native,sizeof(native)) || grants || v.withholding) return 3;
            if (!update_focus(&wire,&v,1) || grants) return 4;
            continue;
        }
        if (i==2) {
            if (!media(&wire,&v,STOP,stop,2) || grants || v.withholding ||
                v.requested_focus!=PROJECTED || v.granted_focus!=NATIVE) return 5;
            continue;
        }
        if (i==3) {
            if (!audio_message(&v,0,STOP,stop,2) || !update_focus(&wire,&v,1) ||
                grants!=1 || v.withholding) return 6;
            continue;
        }
        now+=999;
        if (!update_focus(&wire,&v,1) || grants || !v.withholding) return 7;
        ++now;
        if (!update_focus(&wire,&v,1) || grants!=1 || v.withholding) return 8;
        /* Observed STOP 5596 ms after return. The late window remains 5 s
         * from the actual grant. Also test expiry at the exact boundary. */
        now+=i==4?5000:3596;
        if (!media(&wire,&v,STOP,stop,2) || grants!=1) return 9;
        now+=20;
        if (!media(&wire,&v,START,start,sizeof(start))) return 10;
        if (grants!=(i==4?1:2)) return 11;
    }
    return 0;
}
