/* Same foreground checks in the isolated SW receiver. No transport or physical output. */
#define I30_SHARED_AUDIO 1
#define I30_RUNTIME_ACCELERATION 1
#define I30_VID1_STREAM23 1
#define OASIS_DEV49 1
#define OASIS_FUSION58 1
#define OASIS_STATUS61 1
#define OASIS_ROUTE77 1
#define OASIS_LEASE78 1
#define OASIS_LC78 1
#define OASIS_OPEN87 1
#define OASIS_PC_SW88 1
#define OASIS_ROUTE96_PUBLISH 1
#define OASIS_SW_ROUTE170 1
#define exercise mic_baseline
#include "ce_mic_surface.c"
#undef exercise

static I30TrialChannels channels;
static I30Playback playback;
static uint8_t pcm[I30_MIX_BLOCK_BYTES];
static unsigned revoke,checks173,submitted;

MMRESULT i30_playback_write(I30Playback *out, const BYTE *data, DWORD size)
{
    if (out!=&playback || size!=sizeof(pcm) || data!=pcm || !out->can_submit)
        return MMSYSERR_NOERROR;
    camera=revoke==1;
    ++checks173;
    if (!out->can_submit(out->submit_context) || revoke==2)
        return MMSYSERR_ALLOCATED;
    ++submitted;
    return MMSYSERR_NOERROR;
}

int exercise(void)
{
    Projection v={.window=PROJECTION,.usb_audio=1,.audio_focused=1,.audio_output=&playback,
                  .shared_audio=&channels};
    for (unsigned active=0;active<2;active++) {
        for (revoke=0;revoke<3;revoke++) {
            camera=checks173=submitted=0;
            channels.audio.output_in_progress=active;
            v.output_preempted=0;
            unsigned rc=write_shared_audio(&v,pcm,sizeof(pcm));
            if (checks173!=1 || submitted!=!revoke || rc!=(revoke?2:0)) return 1;
            if (v.output_preempted!=(active && revoke==1)) return 2;
            if (playback.can_submit || playback.submit_context || v.audio_output!=&playback)
                return 3;
        }
    }
    return 0;
}
