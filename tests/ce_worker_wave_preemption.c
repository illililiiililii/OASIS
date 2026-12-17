/* Exercise rear-camera revocation with the production video worker branch. */
#define I30_VIDEO_WORKER 1
#define I30_RUNTIME_ACCELERATION 1
#define exercise exercise_mic_surface
#include "ce_mic_surface.c"
#undef exercise

CE_HANDLE GetForegroundWindow(void) { return NULL; }

#define WORKER_REVOKED ((CE_HANDLE)5)
static I30Playback playback;
static I30Capture capture;
static uint8_t wave_buffer[2], worker_buffer[2];
static unsigned deny_revoke, deny_release, event_calls, wire_calls, out_closes, in_closes, frees, invalid;

int EventModify(CE_HANDLE event, uint32_t action)
{
    if (event != WORKER_REVOKED || action != 3)
        ++invalid;
    ++event_calls;
    return !deny_revoke;
}

void OutputDebugStringW(const CE_WCHAR *text) { (void)text; }

void *LocalFree(void *buffer)
{
    if (buffer != wave_buffer)
        ++invalid;
    ++frees;
    return NULL;
}

MMRESULT i30_playback_release(I30Playback *device)
{
    if (device != &playback)
        ++invalid;
    ++out_closes;
    return deny_release ? WAVERR_STILLPLAYING : MMSYSERR_NOERROR;
}

MMRESULT i30_capture_release(I30Capture *device)
{
    if (device != &capture)
        ++invalid;
    ++in_closes;
    return deny_release ? WAVERR_STILLPLAYING : MMSYSERR_NOERROR;
}

static int reject_focus(void *context, unsigned channel, unsigned flags, const uint8_t *data, unsigned size)
{
    (void)context;
    if (channel != VIDEO_CHANNEL || flags || size != 6 || data[1] != 8 || data[3] != NATIVE)
        ++invalid;
    ++wire_calls;
    return 0;
}

static int check(unsigned revoke_failure, unsigned release_failure)
{
    static const I30SecureChannel wire = {.send = reject_focus};
    Projection video = {.wire = &wire, .window = PROJECTION, .requested_focus = PROJECTED,
                        .granted_focus = PROJECTED, .worker = {.revoked = WORKER_REVOKED, .pending = 1,
                                                              .data = worker_buffer, .capacity = 2, .size = 2},
                        .audio_output = &playback, .audio_block = wave_buffer, .audio_used = 2, .audio_focused = 1,
                        .mic_input = &capture, .mic_active = 1, .mic_pending = 1, .mic_frame_ready = 1};
    camera = 1;
    deny_revoke = revoke_failure;
    deny_release = release_failure;
    event_calls = wire_calls = out_closes = in_closes = frees = invalid = 0;
    worker_buffer[0] = 0x56;

    if (update_focus(&wire, &video, 1) || invalid || event_calls != 1 || wire_calls != !revoke_failure ||
        out_closes != 1 || in_closes != 1 || frees != 1 || video.audio_output || video.audio_block ||
        video.audio_focused || video.audio_used || video.mic_input || video.mic_active || video.mic_pending ||
        video.mic_frame_ready || video.granted_focus != PROJECTED ||
        !video.worker.pending || video.worker.data != worker_buffer || video.worker.size != 2 ||
        worker_buffer[0] != 0x56)
        return 0;
    stop_microphone(&video);
    release_audio(&video);
    return !invalid && out_closes == 1 && in_closes == 1 && frees == 1;
}

int exercise(void)
{
    return !check(1, 0) || !check(1, 1) || !check(0, 0) || !check(0, 1);
}
