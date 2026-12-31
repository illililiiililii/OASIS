#include "ce_aa_projection.h"
#if defined(OASIS_PC_IDLE191) && !defined(OASIS_PC_SPLIT190)
#error Guide idle release requires the isolated split worker
#endif
#ifdef I30_DEVICE_ROUTE_STATUS
#if !defined(I30_DEVICE_BUILD) || !defined(I30_USB_GUIDANCE) || !defined(I30_RUNTIME_ACCELERATION) || \
    !defined(I30_VIDEO_WORKER) || defined(OASIS_FUSION58) || defined(OASIS_EXTERNAL91)
#error Device status needs the native USB guidance and SW worker profile
#endif
#define OASIS_STATUS61 1
#define OASIS_ROUTE77 1
#define OASIS_LEASE78 1
#define OASIS_ROUTE96_PUBLISH 1
#define OASIS_OBSERVE_WAVE170 1
#endif
#if defined(OASIS_SW_COPY173) && !defined(OASIS_SW_ROUTE170)
#error Copy-time preemption trial requires route170
#endif
#ifdef OASIS_SW_ROUTE170
#if !defined(OASIS_FUSION58) || !defined(OASIS_PC_SW88) || !defined(OASIS_ROUTE96_PUBLISH) || \
    !defined(OASIS_LC78) || !defined(OASIS_LEASE78) || defined(I30_DEVICE_BUILD) || defined(OASIS_EXTERNAL91)
#error Requires the isolated SW-only PC USB route with both integer decoders
#endif
#define OASIS_OBSERVE_WAVE170 1
#endif
#ifdef OASIS_IDLE62
#include "experiments/idle62.h"
#endif
#include "experiments/ce_audio50.h"
#include "ce_aa_usb.h"
#ifdef OASIS_CLAIM56
#include "experiments/return56.h"
#endif

#include "ce_aa_video.h"
#include "ce_aa_native_win.h"
#ifdef OASIS_LC50
#include "experiments/ce_lc50.h"
#endif
#include "ce_aa_field_diag.h"
#ifdef I30_FIELD_DIAGNOSTICS
#define FIELD_EVENT(video, name, a, b) i30_field_event((video)->diag, name, a, b)
#else
#define FIELD_EVENT(video, name, a, b) ((void)0)
#endif
#ifdef I30_CE_DDRAW_OUTPUT
#include "ce_aa_ddraw.h"
#ifdef I30_DDRAW_RECHECK_TRIAL
int PostMessageW(CE_HANDLE, uint32_t, uint32_t, int32_t);
#endif
int32_t SendMessageW(CE_HANDLE, uint32_t, uint32_t, int32_t);
#endif
#ifdef I30_CE_WAVE_NATIVE
#include "ce_wave.h"
#endif
#ifdef I30_SHARED_AUDIO
#include "experiments/ce_guidance_channels.h"
#endif
#ifdef I30_UI_CONFIG_EXPERIMENT
#include "ce_aa_uiconfig.h"
#endif

CE_HANDLE GetForegroundWindow(void);
CE_HANDLE GetDC(CE_HANDLE);
CE_HANDLE GetDCEx(CE_HANDLE, CE_HANDLE, uint32_t);
int GetClipBox(CE_HANDLE, CeRect *);
int ReleaseDC(CE_HANDLE, CE_HANDLE);
void *LocalAlloc(uint32_t, uint32_t);
uint32_t GetFileAttributesW(const CE_WCHAR *);
void *LocalFree(void *);
int32_t SendMessageTimeout(CE_HANDLE, unsigned, uint32_t, int32_t, unsigned, unsigned, uint32_t *);

#ifndef I30_VIRTUAL_LCD_BENCH
static CE_HANDLE render_pending = (CE_HANDLE)-1;

#ifdef OASIS_COMPACT54
/* Single authenticated USB owner. discover() has joined the last video
 * worker, including failed starts, before releasing our named-event ref. */
void i30_projection_end_discovery(void)
{
    if (render_pending && render_pending != (CE_HANDLE)-1)
        CloseHandle(render_pending);
    render_pending = (CE_HANDLE)-1;
}
#endif

static int automatic_render_pending(void)
{
    if (render_pending == (CE_HANDLE)-1)
        render_pending = CreateEventW(0, 1, 0, I30_AA_RENDER_PENDING);
    return render_pending && render_pending != (CE_HANDLE)-1 &&
           WaitForSingleObject(render_pending, 0) == 0U;
}
#endif

enum { VIDEO_CHANNEL = I30_PROJECTION_VIDEO_CHANNEL, CONTROL = 4, H264_BASELINE = 3 };
enum { OPEN = 7, CLOSE = 9, PING = 11, GOODBYE = 15, AUDIO_FOCUS_REQUEST = 18 };
enum { DATA = 0, CODEC = 1, SETUP = 0x8000, START = 0x8001, STOP = 0x8002, FOCUS = 0x8007 };
#ifdef I30_UI_CONFIG_EXPERIMENT
/* 0x8009 is HU->phone; a phone sending it here is ignored, never fatal. */
enum { UPDATE_UI_CONFIG_REQUEST = 0x8009, UPDATE_UI_CONFIG_REPLY = 0x800A };
#endif
enum { PROJECTED = 1, NATIVE = 2, PROJECTED_NO_INPUT = 4 };
enum VideoState { ADVERTISED, OPENED, CONFIGURED, STREAMING };
enum { INPUT_CHANNEL = I30_PROJECTION_INPUT_CHANNEL, INPUT_REPORT = 0x8001, KEY_BINDING = 0x8002,
       KEY_BINDING_RESPONSE = 0x8003, INPUT_FEEDBACK = 0x8004 };
#ifdef I30_PROJECTION_NIGHT_SENSOR
enum { SENSOR_CHANNEL = I30_PROJECTION_SENSOR_CHANNEL, SENSOR_START = 0x8001,
       SENSOR_STARTED = 0x8002, SENSOR_EVENT = 0x8003 };
typedef struct CeLocalTime {
    uint16_t year, month, day_of_week, day, hour, minute, second, milliseconds;
} CeLocalTime;
void GetLocalTime(CeLocalTime *time);
#endif

#ifndef I30_AA_DIAGNOSTICS
#define I30_AA_DIAGNOSTICS 0
#endif

#ifdef I30_VIDEO_WORKER
/* One in-flight access unit. The TLS owner writes the packet only while idle.
 * WinCE events transfer ownership in both directions. The worker never sees
 * Projection, the receive buffer, diagnostics or any wire callback. */
typedef struct VideoWorker {
    CE_HANDLE thread, ready, done, stop, revoked, window;
    I30Video *decoder;
    uint8_t *data;
    unsigned capacity, size, code;
#if defined(I30_WORKER_EXCHANGE) || defined(OASIS_DEV48)
    unsigned payload_offset;
#endif
    int pending, can_paint, rendered;
#ifdef OASIS_SPLIT70
    I30VideoGeometry *snapshot;
    unsigned format;
#ifdef OASIS_PACK106
    unsigned prefer_packed;
#endif
#endif
#ifdef I30_FIELD_ACCEL_DETAIL
    /* No handle or reference to the owner's file. Ready/done transfer
     * exclusive ownership of these counters with the access unit. */
    I30FieldDiag counters;
    uint32_t submitted;
#endif
} VideoWorker;
#endif

typedef struct Projection {
    const I30SecureChannel *wire;
#ifdef I30_VIDEO_WORKER
    VideoWorker worker;
#endif
    CE_HANDLE window;
    CE_HANDLE video_stopped;
#ifdef OASIS_CLAIM56
    CE_HANDLE stop_claim;
    Return56 regrant;
#endif
#ifdef OASIS_GRACE19
    CE_HANDLE local_exit;
    int goodbye_sent;
    uint32_t goodbye_start;
#endif
    I30Video *decoder;
#ifdef I30_RUNTIME_ACCELERATION
    enum I30Acceleration acceleration;
#ifdef OASIS_FUSION58
#if !defined(I30_VID1_STREAM23) || defined(I30_DEVICE_BUILD) || (defined(I30_VIDEO_WORKER) && !defined(OASIS_SPLIT70))
#error Fusion requires the synchronous PC VID1 receiver
#endif
    unsigned alternate58, shown58, params58, ready58;
#endif
#ifdef OASIS_STATUS61
    CE_HANDLE link61, mode61;
#ifdef OASIS_ROUTE77
    CE_HANDLE monitor77, wave77;
#ifdef OASIS_ROUTE96_PUBLISH
    CE_HANDLE route96;
#endif
#endif
#ifdef OASIS_IDLE62
    Idle62 quiet;
#endif
#endif
#endif
#ifdef I30_FIELD_DIAGNOSTICS
    I30FieldDiag *diag;
    unsigned diag_presented;
#endif
#ifdef I30_CE_DDRAW_OUTPUT
    uint8_t *ddraw_frame;
    unsigned ddraw_capacity;
    int ddraw_attempted, ddraw_disabled;
#endif
    enum VideoState state;
    uint32_t session;
    unsigned requested_focus, granted_focus;
#ifdef I30_RETURN15_TRIAL
    /* One previously granted request, bound to the same video channel.
     * Never paint or send focus in response to STOP. */
    enum { R15_NONE, R15_YIELDED, R15_RETURNED, R15_WAIT_START } return15;
    uint32_t return15_tick;
#ifdef OASIS_DRAIN_TRIAL
    unsigned withholding;
    uint32_t withhold_since;
#endif
    unsigned await_restart_picture;
#endif
    int stock_focus_pending;
    int rendered;
    int input, input_open, input_bound, touch_enabled, pointer_down;
#ifdef I30_CE_WAVE_NATIVE
    int playback, usb_audio, audio_focused;
#ifdef OASIS_PC_SPLIT190
#if !defined(OASIS_PC_A010_SW) || !defined(I30_DEVICE_ROUTE_STATUS) || !defined(OASIS_FOCUS57) || !defined(I30_SHARED_AUDIO) || defined(OASIS_EXTERNAL91)
#error Split comparison requires the isolated A010 guidance worker
#endif
    int external91;
#ifdef OASIS_PC_IDLE191
    int guide_stopped191;
#ifdef OASIS_PC_RESERVE205
    enum { GUIDE_NONE, GUIDE_RETURNED, GUIDE_BEFORE_GAIN } guide_handoff;
#endif
#endif
#endif
#ifdef OASIS_EXTERNAL91
#if !defined(OASIS_PC_SW88) || defined(I30_DEVICE_BUILD) || !defined(I30_SHARED_AUDIO)
#error Only the PC SW guidance trial uses the external media route
#endif
    int external91;
#ifdef OASIS_READY95
    unsigned waited95;
#ifdef OASIS_PRIME95
#ifndef OASIS_STAGE95
#error PC prompt prime requires a prepared WaveOut slot
#endif
    unsigned priming95;
#ifdef OASIS_RETURNED96
    const WAVEHDR *returned96;
#if defined(OASIS_BOTH97) && defined(OASIS_FLOW_FIXTURE94)
    unsigned second_completion97;
#endif
#endif
#ifdef OASIS_RING95
    const WAVEHDR *waiting_header95;
    CE_HANDLE waiting_window95;
    uint32_t waiting_session95;
    unsigned waited_header95;
#endif
#endif
#endif
#endif
    enum VideoState audio_state;
#ifdef OASIS_LC50
    LC50 lc;
#ifdef OASIS_WORK65
    struct Decode65 *aac65;
#endif
#ifdef OASIS_COMPACT54
    unsigned startup_aus;
#ifdef OASIS_RETIRE56
    int lost_music_focus;
#ifdef OASIS_FOCUS57
    unsigned media_grant, restore_focus, valid_lc_asc;
#ifdef OASIS_RESUME61
#if defined(I30_DEVICE_BUILD) || !defined(OASIS_OWNER54) || !defined(OASIS_LC_REJOIN50)
#error Resume61 requires the PC AAC owner and rejoin profile
#endif
    unsigned renewed_echo;
#endif
#endif
#endif
#endif
#endif
#ifdef I30_FIELD_ACCEL_DETAIL
    uint32_t music_wait_tick;
    unsigned music_wait;
#endif
    uint32_t audio_session;
    I30Playback *audio_output;
    unsigned audio_used;
    uint8_t *audio_block;
#ifdef I30_SHARED_AUDIO
    enum VideoState guidance_state;
    uint32_t guidance_session;
    unsigned revoked_inflight;
#ifdef OASIS_MEDIA_REJOIN
    enum { RESUME_OFF, RESUME_PAUSED, RESUME_GRANTED, RESUME_WAIT, RESUME_READY } resume_phase;
    uint32_t paused_session, resume_seq, resume_tick;
    int resume_picture, close_pending;
#ifdef OASIS_OWNER54
    int input_picture;
#endif
#ifdef OASIS_YIELD51
    unsigned music_without_video, tested_loss;
#endif
#endif
#ifdef I30_SHARED_PREEMPT
    int output_preempted;
#endif
    I30TrialChannels *shared_audio;
    uint64_t shared_audio_time;
    uint64_t shared_audio_due, busy_deadline;
#ifdef OASIS_PROMPT_GAP
    uint64_t gap_next, gap_end;
#if defined(I30_SHARED_PREEMPT) && (defined(I30_DEVICE_BUILD) || defined(OASIS_REACQUIRE182))
#define I30_GAP_LEASE 1
    /* The quiet bridge owns no mixer ticket. Its foreground check runs
     * synchronously inside the same WaveOut submission as normal PCM. */
    enum { GAP_IDLE, GAP_SUBMITTING, GAP_REVOKED } gap_lease;
#endif
#ifdef OASIS_A009
    unsigned mixed_started;
#endif
#endif
#ifdef OASIS_JOIN_20
    uint64_t pair_until;
    unsigned missed_prompt;
#endif
    uint32_t shared_audio_tick;
#endif
#if defined(I30_PCM_CREDIT_TRIAL) && !defined(I30_VIRTUAL_LCD_BENCH)
#error PCM credit experiment requires isolated playback
#endif
/* The device uses bounded retry only for USB playback. No service change. */
#if defined(I30_DEVICE_BUILD) || defined(I30_PCM_CREDIT_TRIAL) || defined(OASIS_FUSION58)
#define I30_PCM_BACKPRESSURE 1
    uint8_t *held_pcm;
    unsigned held_size, held_offset;
    uint32_t held_since;
#endif
#if I30_AA_DIAGNOSTICS
    int first_audio_queued;
#endif
#endif
#ifdef I30_PROJECTION_NIGHT_SENSOR
    int sensor_open, sensor_subscribed, night_mode;
    uint32_t next_night_sample;
#endif
#ifdef I30_CE_WAVE_CAPTURE
    int microphone, mic_active, mic_pending, mic_frame_ready;
    enum VideoState mic_state;
    uint32_t mic_session;
    uint64_t mic_stamp;
    I30Capture *mic_input;
#endif
    unsigned x, y, touch_timeouts, frames_presented;
#if I30_AA_DIAGNOSTICS
    unsigned diag_messages;
#endif
    uint32_t next_poll, last_tick;
    uint64_t touch_time;
#ifdef I30_UI_CONFIG_EXPERIMENT
    int ui_config_requested;
    I30UiConfig ui_config_reply;
#endif
} Projection;

#ifdef OASIS_ROUTE96_PUBLISH
#if !defined(OASIS_ROUTE77) || !defined(OASIS_LEASE78) || !defined(I30_CE_WAVE_NATIVE)
#error Requires session monitor and ordered lease retirement
#endif
#include "ce_aa_route96.h"
#endif
#ifdef OASIS_STATUS61
/* Session-owned manual events are observations only. They cannot grant focus,
 * signal a return, change settings or extend the lifetime of a frame. */
static void clear61(CE_HANDLE *handle)
{
    if (*handle) {
        EventModify(*handle, 2U);
        CloseHandle(*handle);
        *handle = 0;
    }
}
static CE_HANDLE publish61(const CE_WCHAR *name)
{
    CE_HANDLE h = CreateEventW(0, 1, 0, name);
#ifdef OASIS_OBSERVE_WAVE170
    /* A live publisher or an overlapping observer already holds this
     * name. Never signal or reset an event that belongs to someone else. */
    if (h && GetLastError() == CE_ERROR_ALREADY_EXISTS) {
        CloseHandle(h);
        return 0;
    }
#endif
    if (h && !SetEvent(h)) {
        CloseHandle(h);
        return 0;
    }
    return h;
}
#ifdef OASIS_ROUTE77
static void retire_monitor77(Projection *v)
{
    clear61(&v->monitor77);
#ifdef OASIS_ROUTE96_PUBLISH
    clear61(&v->route96);
#endif
}
static void wave_lease77(Projection *v)
{
#ifdef OASIS_OBSERVE_WAVE170
    if (v->monitor77 && !v->audio_output && !i30_playback_observation_clear())
        retire_monitor77(v);
#endif
    if (v->monitor77 && v->audio_output && !v->wave77) {
        v->wave77 = publish61(L"OASIS.77.Wave");
        if (!v->wave77) retire_monitor77(v);
    }
}
#endif
#endif

#ifdef OASIS_OBSERVE_WAVE170
/* Observation only. The ordinary product mixer has no split guidance
 * route. Publish the monitor last and withdraw it first on teardown. */
static void begin_route165(Projection *video)
{
#ifdef OASIS_PC_SPLIT190
    const CE_WCHAR *name = music_path96(video->playback, !video->external91, video->external91);
#else
    const CE_WCHAR *name = music_path96(video->playback, video->usb_audio, 0);
#endif
    video->link61 = publish61(L"OASIS.61.Service");
    if (!video->link61 || !name || !i30_playback_observation_clear()) return;
    video->route96 = publish61(name);
    if (!video->route96) return;
    video->monitor77 = publish61(L"OASIS.77.Monitor");
    if (!video->monitor77) clear61(&video->route96);
}

#endif

#ifdef I30_DEVICE_ROUTE_STATUS
static void observe_frame165(Projection *video, int rendered, int can_paint)
{
    if (!can_paint || video->granted_focus != PROJECTED || video->acceleration != I30_ACCEL_SOFTWARE)
        clear61(&video->mode61);
    else if (rendered > 0 && video->link61 && !video->mode61 && video->window &&
             i30_projection_surface() == video->window)
        video->mode61 = publish61(L"OASIS.61.SW");
}
#endif

#if I30_AA_DIAGNOSTICS
static void debug_number(const CE_WCHAR *label, uint32_t value)
{
    CE_WCHAR line[96];
    unsigned length = 0, digits = 0;
    char reverse[10];
    while (*label && length < 82U)
        line[length++] = *label++;
    do {
        reverse[digits++] = (char)('0' + value % 10U);
        value /= 10U;
    } while (value);
    while (digits)
        line[length++] = (CE_WCHAR)reverse[--digits];
    line[length++] = '\r';
    line[length++] = '\n';
    line[length] = 0;
    OutputDebugStringW(line);
}

static void report_projection_message(Projection *video, unsigned channel, unsigned flags,
                                      unsigned code, unsigned length)
{
    unsigned sequence = ++video->diag_messages;
    if (channel == VIDEO_CHANNEL && (code == DATA || code == CODEC) &&
        sequence > 4U && sequence % 30U != 0U)
        return;
    OutputDebugStringW(L"I30_AA_DIAG event=projection_message\r\n");
    debug_number(L"I30_AA_DIAG guest_tick=", GetTickCount());
    debug_number(L"I30_AA_DIAG message_seq=", sequence);
    debug_number(L"I30_AA_DIAG channel=", channel);
    debug_number(L"I30_AA_DIAG flags=", flags);
    debug_number(L"I30_AA_DIAG message_id=", code);
    debug_number(L"I30_AA_DIAG message_len=", length);
}
#endif

static void report_rejected_message(unsigned channel, unsigned flags, unsigned code)
{
    static const char hex[] = "0123456789abcdef";
    CE_WCHAR line[] = L"i30 CE projection rejected AAP channel 00 flags 0 id 0000.\r\n";
    line[39] = hex[(channel >> 4) & 15U];
    line[40] = hex[channel & 15U];
    line[48] = hex[flags & 15U];
    for (unsigned i = 0; i < 4; ++i)
        line[53 + i] = hex[(code >> (12U - 4U * i)) & 15U];
    OutputDebugStringW(line);
#if I30_AA_DIAGNOSTICS
    OutputDebugStringW(L"I30_AA_DIAG event=projection_rejected\r\n");
    debug_number(L"I30_AA_DIAG guest_tick=", GetTickCount());
    debug_number(L"I30_AA_DIAG channel=", channel);
    debug_number(L"I30_AA_DIAG flags=", flags);
    debug_number(L"I30_AA_DIAG message_id=", code);
#endif
}

CE_HANDLE i30_projection_surface(void)
{
#ifdef I30_VIRTUAL_LCD_BENCH
    /* The isolated virtual-phone image owns the LCD for this test. */
    return (CE_HANDLE)1;
#else
    CE_HANDLE window = FindWindowW(I30_NAVIGATION_PROJECTION_CLASS, 0);
    if (window) {
        CeRect rect;
        return (IsWindowVisible(window) || automatic_render_pending()) && i30_stock_display_safe() &&
               i30_projection_above_map(window, GetWindow(window, CE_GW_OWNER)) &&
               GetClientRect(window, &rect) && rect.right - rect.left == I30_VIDEO_WIDTH &&
               rect.bottom - rect.top == I30_VIDEO_HEIGHT ? window : 0;
    }
    window = FindWindowW(L"I30.GD13MY.VideoSurface.1", 0);
    if (!window)
        window = FindWindowW(0, I30_PROJECTION_WINDOW_TITLE);
    return window && window == GetForegroundWindow() ? window : 0;
#endif
}

CE_HANDLE i30_projection_target(void)
{
#ifndef I30_VIRTUAL_LCD_BENCH
    CE_HANDLE window = FindWindowW(I30_NAVIGATION_PROJECTION_CLASS, 0);
    if (window)
        return GetWindow(window, CE_GW_OWNER) ? window : 0;
#endif
    return i30_projection_surface();
}

int i30_projection_has_input(CE_HANDLE window)
{
#ifdef I30_VIRTUAL_LCD_BENCH
    (void)window;
    return 0;
#else
    return window && window == FindWindowW(I30_NAVIGATION_PROJECTION_CLASS, 0);
#endif
}

static int take_varint(const uint8_t **bytes, unsigned *size, uint32_t *value)
{
    *value = 0;
    for (unsigned shift = 0; shift < 32U && *size; shift += 7) {
        uint32_t byte = **bytes;
        ++*bytes;
        --*size;
        if (shift == 28U && byte > 15U)
            return 0;
        *value |= (byte & 127U) << shift;
        if (!(byte & 128U))
            return 1;
    }
    return 0;
}

static int fields(const uint8_t *bytes, unsigned size, uint32_t *field1, uint32_t *field2)
{
    unsigned seen = 0;
    while (size) {
        uint32_t tag, value;
        if (!take_varint(&bytes, &size, &tag) || tag < 8U)
            return -1;
        switch (tag & 7U) {
        case 0:
            if (!take_varint(&bytes, &size, &value))
                return -1;
            if (tag == 8U) {
                *field1 = value;
                seen |= 1U;
            } else if (tag == 16U) {
                *field2 = value;
                seen |= 2U;
            }
            break;
        case 1:
            if (size < 8)
                return -1;
            size -= 8;
            bytes += 8;
            break;
        case 2:
            if (!take_varint(&bytes, &size, &value) || value > size)
                return -1;
            size -= value;
            bytes += value;
            break;
        case 5:
            if (size < 4)
                return -1;
            size -= 4;
            bytes += 4;
            break;
        default:
            return -1;
        }
    }
    return (int)seen;
}

#ifdef I30_CE_DDRAW_OUTPUT
static void yield_ddraw(Projection *video)
{
    if (video->ddraw_attempted) {
        uint32_t ignored;
        SendMessageTimeout(video->window, I30_DDRAW_YIELD_MESSAGE, 0, 0, 0, 100, &ignored);
        video->ddraw_attempted = 0;
    }
}

static void free_ddraw_frame(Projection *video)
{
    if (video->ddraw_frame)
        LocalFree(video->ddraw_frame);
    video->ddraw_frame = 0;
    video->ddraw_capacity = 0;
}
#endif

#ifdef I30_CE_WAVE_CAPTURE
static void stop_microphone(Projection *video);
#endif
#ifdef I30_CE_WAVE_NATIVE
static void release_audio(Projection *video);
#endif

#ifdef I30_VIDEO_WORKER
static void close_worker(VideoWorker *job);
#endif

static void reset_video(Projection *video)
{
#ifdef OASIS_CLAIM56
    video->regrant.pending=0;
#endif
#ifdef OASIS_MEDIA_REJOIN
    /* A late video STOP can keep the audio lease, never the old picture
     * or its in-flight echo. A new START must present before we ping. */
    video->resume_picture = 0;
#ifdef OASIS_OWNER54
    video->input_picture = 0;
#endif
    if (video->resume_phase == RESUME_WAIT || video->resume_phase == RESUME_READY)
        video->resume_phase = RESUME_GRANTED;
#endif
#ifdef I30_VIDEO_WORKER
    close_worker(&video->worker);
#endif
#ifdef I30_CE_DDRAW_OUTPUT
    yield_ddraw(video);
    free_ddraw_frame(video);
#ifndef I30_RUNTIME_ACCELERATION
    video->ddraw_disabled = 0;
#endif
#endif
#ifdef I30_CE_WAVE_CAPTURE
    video->mic_frame_ready = 0;
    stop_microphone(video);
#endif
    i30_video_close(video->decoder);
    video->decoder = 0;
    video->requested_focus = 0;
    video->granted_focus = NATIVE;
#ifdef OASIS_STATUS61
    clear61(&video->mode61);
#endif
#ifdef I30_RETURN15_TRIAL
    video->return15 = R15_NONE;
#endif
#ifdef OASIS_DRAIN_TRIAL
    video->withholding = 0;
#endif
}

#ifdef I30_RETURN15_TRIAL
/* A delayed STOP has no transaction ID. Limit the entire return through
 * START to one trial window, measured from the grant, not from STOP. */
static int return15_valid(const Projection *video)
{
    return (uint32_t)(GetTickCount() - video->return15_tick) < 5000U &&
        video->window && i30_projection_surface() == video->window;
}
#endif

static void stop_video(Projection *video)
{
    const int streaming = video->state == STREAMING;
    /* STOP after yielding to a stock screen closes the decoder. Keep the
     * phone's projected focus request so it can receive the return grant. */
#ifdef OASIS_CLAIM56
    const Return56 held=video->regrant;
#endif
    const unsigned resume_focus = streaming && video->granted_focus == NATIVE &&
        (i30_projection_surface() != video->window
#ifdef OASIS_CLAIM56
         || held.pending
#endif
#ifdef OASIS_DRAIN_TRIAL
         || (video->withholding && video->return15 == R15_YIELDED)
#endif
        ) ? video->requested_focus : 0;
#ifdef I30_RETURN15_TRIAL
#ifdef I30_TRACE16
    OutputDebugStringW(video->granted_focus == PROJECTED ?
        L"OASIS16 STOP projected\r\n" : L"OASIS16 STOP other\r\n");
#endif
    const int late = streaming && video->return15 == R15_RETURNED && return15_valid(video) &&
        video->requested_focus == PROJECTED && video->granted_focus == PROJECTED;
#endif
    if (streaming && video->rendered && video->video_stopped) {
#ifdef OASIS_CLAIM56
        // Arm before publishing STOP. A second STOP without a displayed
        // restart is not a second grant and cannot renew the deadline.
        if (!video->await_restart_picture) {
            if (!video->stop_claim) {
                video->stop_claim=CreateEventW(0,0,0,I30_AA_STOP_CLAIM);
                if (video->stop_claim && GetLastError()==183U) {
                    CloseHandle(video->stop_claim);
                    video->stop_claim=0;
                }
            }
            if (video->stop_claim && !SetEvent(video->stop_claim)) {
                CloseHandle(video->stop_claim);
                video->stop_claim=0;
            }
        }
#endif
        SetEvent(video->video_stopped);
#ifdef I30_RETURN15_TRIAL
        video->await_restart_picture = 1;
#endif
    }
    reset_video(video);
    if (streaming) {
        video->state = CONFIGURED;
        video->requested_focus = resume_focus;
#ifdef OASIS_CLAIM56
        if (resume_focus) video->regrant=held;
#endif
#ifdef I30_RETURN15_TRIAL
        if (late) {
            video->return15 = R15_WAIT_START;
            OutputDebugStringW(L"R15: STOP after regrant.\r\n");
        }
#endif
    }
}

static CE_HANDLE begin_paint(void *window)
{
#ifdef I30_VIRTUAL_LCD_BENCH
    (void)window;
    return GetDC(0);
#else
    if (i30_projection_surface() != window)
        return 0;
    if (window != FindWindowW(I30_NAVIGATION_PROJECTION_CLASS, 0))
        return GetDC(window);
    if (!IsWindowVisible(window)) {
        uint32_t visible = 0;
        /* The first decoded picture may be the only frame of a static screen. */
        if (!SendMessageTimeout(window, I30_FIRST_PICTURE_MESSAGE, 0, 0, 0, 100, &visible) || !visible ||
            i30_projection_surface() != window)
            return 0;
    }
    enum { DCX_CACHE = 2, DCX_CLIPSIBLINGS = 0x10, NULLREGION = 1 };
    CE_HANDLE dc = GetDCEx(window, 0, DCX_CACHE | DCX_CLIPSIBLINGS);
    CeRect visible;
    if (dc && (GetClipBox(dc, &visible) <= NULLREGION || !i30_stock_display_safe())) {
        ReleaseDC(window, dc);
        return 0;
    }
    return dc;
#endif
}

static void end_paint(void *window, CE_HANDLE dc)
{
#ifdef I30_VIRTUAL_LCD_BENCH
    (void)window;
    ReleaseDC(0, dc);
#else
    ReleaseDC(window, dc);
#endif
}

#ifdef I30_VIDEO_WORKER
#ifdef OASIS_SPLIT70
#include "experiments/snapshot70.h"
#ifdef OASIS_PLANE89
extern int i30_repaint89(I30Video *, const I30VideoTarget *, const I30VideoGeometry *, const uint8_t *);
#endif
#else
static CE_HANDLE worker_begin(void *context)
{
    VideoWorker *job = context;
    if (WaitForSingleObject(job->revoked, 0) != 258U)
        return 0;
    CE_HANDLE dc = begin_paint(job->window);
    if (dc && WaitForSingleObject(job->revoked, 0) != 258U) {
        end_paint(job->window, dc);
        return 0;
    }
    return dc;
}

static void worker_end(void *context, CE_HANDLE dc)
{
    VideoWorker *job = context;
    end_paint(job->window, dc);
}

#ifdef I30_WORKER_VIDEO_LEASE
static int worker_video_valid(void *context)
{
    VideoWorker *job = context;
    return WaitForSingleObject(job->revoked, 0) == 258U &&
           i30_projection_surface() == job->window;
}
#endif

#endif
static uint32_t video_worker(void *context)
{
    VideoWorker *job = context;
#ifdef OASIS_SPLIT70
    const I30VideoTarget target = {.context=job, .present_uyvy=packed70, .present_yuv=planar70};
#else
    const I30VideoTarget target = { .context = job, .begin = worker_begin, .end = worker_end,
#ifdef I30_WORKER_VIDEO_LEASE
        .valid = worker_video_valid,
#endif
    };
#endif
    for (;;) {
        uint32_t status = WaitForSingleObject(job->ready, 250);
        if (WaitForSingleObject(job->stop, 0) != 258U)
            return 0;
        if (status == 258U)
            continue;
        if (status != 0)
            return 1;
#ifdef OASIS_SPLIT70
        job->format = 0;
        job->rendered = i30_video_push(job->decoder, job->can_paint ? &target : 0,
                                       job->data + job->payload_offset, job->size);
#elif defined(OASIS_DEV48)
        job->rendered = i30_video_owned47(job->decoder, job->can_paint ? &target : 0,
                                          job->data + job->payload_offset, job->size);
#elif defined(I30_WORKER_EXCHANGE)
        uint8_t *payload = job->data;
        payload += job->payload_offset;
        job->rendered = i30_video_push(job->decoder, job->can_paint ? &target : 0, payload, job->size);
#elif defined(OASIS_DEV47)
        job->rendered = i30_video_owned47(job->decoder, job->can_paint ? &target : 0, job->data, job->size);
#else
        job->rendered = i30_video_push(job->decoder, job->can_paint ? &target : 0, job->data, job->size);
#endif
        if (!SetEvent(job->done))
            return 1;
    }
}

static void close_worker(VideoWorker *job)
{
    if (job->thread) {
        SetEvent(job->revoked);
        SetEvent(job->stop);
        SetEvent(job->ready);
        /* Never unload the DLL or reuse the decoder under a running thread. */
        while (WaitForSingleObject(job->thread, 250) != 0)
            Sleep(1);
        CloseHandle(job->thread);
    }
    if (job->ready) CloseHandle(job->ready);
    if (job->done) CloseHandle(job->done);
    if (job->stop) CloseHandle(job->stop);
    if (job->revoked) CloseHandle(job->revoked);
#ifdef OASIS_SPLIT70
    if (job->snapshot) LocalFree(job->snapshot);
#endif
    if (job->data) LocalFree(job->data);
    *job = (VideoWorker){0};
}

static void start_worker(Projection *video)
{
#ifdef OASIS_SPLIT70
#ifdef OASIS_PLANE89
    if (video->acceleration != I30_ACCEL_DDRAW) return;
#ifdef OASIS_PACK106
    video->worker.snapshot = LocalAlloc(0, sizeof(I30VideoGeometry) + 768000U);
#else
    video->worker.snapshot = LocalAlloc(0, sizeof(I30VideoGeometry) + 576000U);
#endif
#else
    if (video->acceleration != I30_ACCEL_DSP) return;
    video->worker.snapshot = LocalAlloc(0, sizeof(I30VideoGeometry) + 768000U);
#endif
    if (!video->worker.snapshot) return;
#else
    if (video->acceleration != I30_ACCEL_SOFTWARE)
        return;
#endif
    /* Resolve the process-wide lazy event before two threads query visibility. */
    (void)automatic_render_pending();
    VideoWorker *job = &video->worker;
    job->window = video->window;
    job->decoder = video->decoder;
    job->ready = CreateEventW(0, 0, 0, 0);
    job->done = CreateEventW(0, 0, 0, 0);
    job->stop = CreateEventW(0, 1, 0, 0);
    job->revoked = CreateEventW(0, 1, 0, 0);
    if (job->ready && job->done && job->stop && job->revoked)
        job->thread = CreateThread(0, 0, video_worker, job, 0, 0);
    if (!job->thread) {
        close_worker(job);
        OutputDebugStringW(L"i30 video worker unavailable, using synchronous GDI.\r\n");
    } else {
        OutputDebugStringW(L"i30 one-slot GDI video worker started.\r\n");
    }
}

#if defined(I30_WORKER_EXCHANGE) || defined(OASIS_DEV48)
static int submit_worker(Projection *video, unsigned code, uint8_t *message, unsigned prefix,
                         unsigned size, int can_paint)
{
    VideoWorker *job = &video->worker;
#else
static int submit_worker(VideoWorker *job, unsigned code, uint8_t *data, unsigned size, int can_paint)
{
#endif
    if (job->pending || size > I30_VIDEO_INPUT_LIMIT || !EventModify(job->revoked, 2U))
        return 0;
#if defined(I30_WORKER_EXCHANGE) || defined(OASIS_DEV48)
    if (!video->wire->exchange ||
        !video->wire->exchange(video->wire->context, message, size + prefix, &job->data, &job->capacity))
        return 0;
    job->payload_offset = I30_AU_HEAD + prefix;
#else
    if (size > job->capacity) {
        if (job->data)
            LocalFree(job->data);
        job->capacity = (size + 65535U) & ~65535U;
#ifdef OASIS_DEV47
        job->data = LocalAlloc(0, job->capacity + 64U);
#else
        job->data = LocalAlloc(0, job->capacity);
#endif
        if (!job->data)
            return 0;
    }
    __builtin_memcpy(job->data, data, size);
#endif
#ifdef I30_FIELD_ACCEL_DETAIL
    if (job->counters.measure_only)
        job->submitted = GetTickCount();
#endif
    job->size = size;
    job->code = code;
    job->can_paint = can_paint;
#ifdef OASIS_PACK106
    job->prefer_packed = can_paint && !video->ddraw_disabled;
#endif
    job->pending = 1;
    return SetEvent(job->ready);
}
#endif

#ifdef I30_CE_DDRAW_OUTPUT
static CE_HANDLE begin_ddraw_fallback(void *context)
{
    return begin_paint(((Projection *)context)->window);
}

static void end_ddraw_fallback(void *context, CE_HANDLE dc)
{
    end_paint(((Projection *)context)->window, dc);
}

static int present_ddraw(void *context, const I30VideoGeometry *geometry, const uint8_t *pixels,
                         unsigned tag)
{
    Projection *video = context;
#ifdef I30_RUNTIME_ACCELERATION
    if (video->acceleration != I30_ACCEL_DDRAW &&
        !(video->acceleration == I30_ACCEL_DSP && tag == I30_DDRAW_UYVY_TAG))
        return 0;
#endif
    const CE_HANDLE window = video->window;
    const unsigned size = i30_ddraw_packet_pixels(geometry, tag);
#ifdef I30_VID1_STREAM23
    /* Remember an observed revocation even if ownership changes again
     * during yield_ddraw. A later grant can only display a new AU. */
    if (tag == I30_DDRAW_UYVY_TAG) {
        if (!window || video->granted_focus == NATIVE ||
            window != FindWindowW(I30_NAVIGATION_PROJECTION_CLASS, 0) ||
            i30_projection_surface() != window) {
            yield_ddraw(video);
            return -1;
        }
        if (video->ddraw_disabled || !size) {
            yield_ddraw(video);
            return 0;
        }
    } else
#endif
    if (video->ddraw_disabled || !size || window != FindWindowW(I30_NAVIGATION_PROJECTION_CLASS, 0) ||
        i30_projection_surface() != window) {
        yield_ddraw(video);
        return 0;
    }
    if (!video->ddraw_frame) {
        /* The GDI candidate ships the provider disabled. Avoid first-frame staging
         * when there is no DLL for the projection window to load. */
        uint32_t attributes = GetFileAttributesW(I30_DDRAW_PROVIDER_PATH);
        if (attributes == UINT32_MAX || (attributes & 0x10U)) {
            I30_FIELD_COUNT(video->diag, dd_unavailable, 1);
            video->ddraw_disabled = 1;
            return 0;
        }
    }
    if (!IsWindowVisible(window)) {
        uint32_t visible = 0;
        if (!SendMessageTimeout(window, I30_FIRST_PICTURE_MESSAGE, 0, 0, 0, 100, &visible) || !visible)
            return 0;
    }
    const unsigned packet_size = sizeof(*geometry) + size;
    const void *payload;
#if defined(I30_VID1_STOCK_STREAM) || defined(I30_VID1_STREAM23)
#ifdef OASIS_PLANE89
    /* The one owner has consumed done. SendMessageW returns before the
     * next submit. The FFmpeg callback already copied the strided planes. */
    if (tag==I30_DDRAW_FRAME_TAG && video->worker.snapshot &&
        geometry==video->worker.snapshot && video->worker.format==2 &&
        !video->worker.pending && size==576000U && pixels==(const uint8_t *)(geometry+1)) {
        payload=geometry;
    } else
#endif
    /* Only the bounded PC decoder owns a checked, contiguous snapshot.
     * SendMessageW consumes the private packet before that callback returns. */
    if (tag == I30_DDRAW_UYVY_TAG) {
        if (!pixels || pixels != (const uint8_t *)(geometry + 1) || size != 768000U)
            return 0;
        payload = geometry;
    } else
#endif
    {
        if (packet_size > video->ddraw_capacity) {
            uint8_t *larger = LocalAlloc(0, packet_size);
            if (!larger) {
                yield_ddraw(video);
                return 0;
            }
            free_ddraw_frame(video);
            video->ddraw_frame = larger;
            video->ddraw_capacity = packet_size;
        }
        I30_STAGE_BEGIN(dd_copy_tick, video->diag);
        __builtin_memcpy(video->ddraw_frame, geometry, sizeof(*geometry));
        __builtin_memcpy(video->ddraw_frame + sizeof(*geometry), pixels, size);
        payload = video->ddraw_frame;
        I30_STAGE_END(dd_copy_tick, video->diag, dd_copy_ms);
    }
    const I30DdrawCopy copy = {tag, packet_size, payload};
    I30_FIELD_COUNT(video->diag, dd_attempts, 1);
    I30_STAGE_BEGIN(dd_send_tick, video->diag);
    int result = SendMessageW(window, I30_DDRAW_COPY_MESSAGE, 0, (int32_t)(uintptr_t)&copy);
#ifdef I30_VID1_STREAM23
    /* The native presenter defers reacquisition for 60 ms after a busy
     * overlay. Retain only this synchronous private snapshot, never a DSP
     * lease. Recheck stock ownership throughout, including inside WM_COPYDATA. */
    for (unsigned retry = 0; !result && tag == I30_DDRAW_UYVY_TAG &&
         !video->ddraw_attempted && retry < 4; ++retry) {
        for (unsigned elapsed = 0; elapsed < 64; elapsed += 4) {
            if (i30_projection_surface() != window || !IsWindowVisible(window))
                return -1;
            Sleep(4);
        }
        if (i30_projection_surface() != window || !IsWindowVisible(window) ||
            FindWindowW(I30_NAVIGATION_PROJECTION_CLASS, 0) != window)
            return -1;
        OutputDebugStringW(L"VID23 overlay retry.\r\n");
        result = SendMessageW(window, I30_DDRAW_COPY_MESSAGE, 0, (int32_t)(uintptr_t)&copy);
    }
#endif
    I30_STAGE_END(dd_send_tick, video->diag, dd_send_ms);
    I30_FIELD_COUNT(video->diag, dd_presented, result == 1);
    I30_FIELD_COUNT(video->diag, dd_unavailable, result == -1);
    if (result != 1)
        yield_ddraw(video);
    video->ddraw_attempted = result == 1;
    video->ddraw_disabled = result == -1;
    if (video->ddraw_disabled)
        free_ddraw_frame(video);
    /* The navigation process can lose ownership during Lock. Avoid
     * converting a suppressed frame for GDI while the camera owns it.
     * begin_paint still checks ownership again immediately before output. */
    if (result != 1 && i30_projection_surface() != window)
        return -1;
    return result == 1;
}

static int present_i420(void *context, const I30VideoGeometry *geometry, const uint8_t *pixels)
{
    return present_ddraw(context, geometry, pixels, I30_DDRAW_FRAME_TAG);
}

#ifdef I30_CE_DSP_VIDEO
static int present_uyvy(void *context, const I30VideoGeometry *geometry, const uint8_t *pixels)
{
#ifdef I30_VID1_STREAM23
    int result = present_ddraw(context, geometry, pixels, I30_DDRAW_UYVY_TAG);
    /* The owner can change while the ARM caller waits for 0x4803. Never
     * authorize a packed-to-GDI retry for a revoked projection surface. */
    Projection *video = context;
    if (!result && (!video->window || video->granted_focus == NATIVE ||
                    i30_projection_surface() != video->window))
        return -1;
    return result;
#else
    return present_ddraw(context, geometry, pixels, I30_DDRAW_UYVY_TAG);
#endif
}
#endif
#endif

static void release_failed_native_focus_audio(Projection *video)
{
    /* Stock owns the surface even if worker revocation or phone notification fails. */
    (void)video;
#ifdef I30_CE_WAVE_CAPTURE
    video->mic_frame_ready = 0;
    stop_microphone(video);
#endif
#ifdef I30_CE_WAVE_NATIVE
    release_audio(video);
#endif
}

static int update_focus(const I30SecureChannel *wire, Projection *video, unsigned unsolicited)
{
#ifdef I30_RETURN15_TRIAL
    if ((video->return15 == R15_WAIT_START || video->return15 == R15_RETURNED) &&
        !return15_valid(video)) {
#ifdef I30_TRACE16
        OutputDebugStringW(L"OASIS16 return expired or revoked\r\n");
#endif
        video->return15 = R15_NONE;
    }
#endif
    if (!video->requested_focus)
        return 1;
    unsigned focus = i30_projection_surface() == video->window ? video->requested_focus : NATIVE;
#ifdef OASIS_CLAIM56
    const int transient = unsolicited && focus==PROJECTED && video->granted_focus==NATIVE &&
        (video->regrant.pending || (video->state==STREAMING && video->return15==R15_YIELDED));
    if (defer_return56(&video->regrant,transient,transient ? GetTickCount() : 0))
        return 1;
#endif
#ifdef OASIS_DRAIN_TRIAL
    /* Bounded PC experiment. Keep the existing NATIVE grant while a retired
     * audio stream is still draining. Continue receiving and servicing all
     * channels. Do not sleep, move either UI deadline, or postpone a reply. */
    if (unsolicited && focus == PROJECTED && video->granted_focus == NATIVE &&
        video->return15 == R15_YIELDED && video->state == STREAMING &&
        video->usb_audio && video->resume_phase == RESUME_PAUSED &&
        (video->revoked_inflight & 1U) && video->audio_state == CONFIGURED &&
        video->audio_session == video->paused_session) {
        uint32_t now = GetTickCount();
        if (!video->withholding) {
            video->withholding = 1;
            video->withhold_since = now;
        }
        if (now - video->withhold_since < 2000U) return 1;
    }
    video->withholding = 0;
#endif
    if (unsolicited && focus == video->granted_focus)
        return 1;
#ifdef I30_VIDEO_WORKER
    if (focus == NATIVE && video->worker.pending && !SetEvent(video->worker.revoked)) {
        release_failed_native_focus_audio(video);
        return 0;
    }
#endif
    const uint8_t reply[] = {0x80, 8, 8, (uint8_t)focus, 16, (uint8_t)unsolicited};
#if defined(I30_CE_DDRAW_OUTPUT) && defined(I30_DDRAW_RECHECK_TRIAL)
    /* A busy USB writer may delay the regular release. Only ask the current
     * owner to re-evaluate its lease. No pixels or pointers cross this queue. */
    if (focus == NATIVE && video->ddraw_attempted && video->window &&
        video->window == FindWindowW(I30_NAVIGATION_PROJECTION_CLASS, 0))
        PostMessageW(video->window, I30_DDRAW_RECHECK_MESSAGE, 0, 0);
#endif
    /* The owner hides its overlay independently on stock priority changes.
     * Notify the phone before synchronously contacting that same UI thread. */
    int sent = wire->send(wire->context, VIDEO_CHANNEL, 0, reply, sizeof(reply));
#ifdef I30_CE_DDRAW_OUTPUT
    if (focus == NATIVE)
        yield_ddraw(video);
#endif
    if (!sent) {
        if (focus == NATIVE)
            release_failed_native_focus_audio(video);
        return 0;
    }
    if (unsolicited) {
        OutputDebugStringW(focus == NATIVE ? L"i30 CE projection yielded to the stock display.\r\n" :
                                             L"i30 CE projection resumed on its authorized surface.\r\n");
    }
    if (video->granted_focus != focus)
        FIELD_EVENT(video, "video_focus", focus, unsolicited);
#ifdef I30_CE_WAVE_CAPTURE
    if (focus != PROJECTED) {
        video->mic_frame_ready = 0;
        stop_microphone(video);
    }
#endif
#ifdef I30_RETURN15_TRIAL
    if (unsolicited && video->state == STREAMING && video->requested_focus == PROJECTED &&
        focus == NATIVE && video->granted_focus == PROJECTED)
        video->return15 = R15_YIELDED;
    else if (unsolicited && video->return15 == R15_YIELDED && focus == PROJECTED) {
        video->return15_tick = GetTickCount();
        video->return15 = R15_RETURNED;
    } else
        video->return15 = R15_NONE;
#endif
#ifdef OASIS_MEDIA_REJOIN
    if (focus != PROJECTED) {
        video->resume_picture = 0;
#ifdef OASIS_OWNER54
        video->input_picture = 0;
#endif
        if (video->resume_phase != RESUME_OFF) video->resume_phase = RESUME_PAUSED;
    }
#endif
    video->granted_focus = focus;
#ifdef OASIS_STATUS61
    if (focus != PROJECTED) clear61(&video->mode61);
#endif
    return 1;
}

static int offer_stock_focus(Projection *video)
{
    if (!video->stock_focus_pending || video->state != CONFIGURED ||
        i30_projection_surface() != video->window)
        return 1;
#ifdef I30_CE_WAVE_NATIVE
#ifndef OASIS_GUIDE60
    if (video->usb_audio && video->playback && video->audio_state < CONFIGURED
#if defined(OASIS_EXTERNAL91) || defined(OASIS_PC_SPLIT190)
        && !video->external91
#endif
        )
        return 1;
#endif
#endif
    video->stock_focus_pending = 0;
    video->requested_focus = PROJECTED;
    if (!update_focus(video->wire, video, 1))
        return 0;
#if I30_AA_DIAGNOSTICS
    OutputDebugStringW(L"I30_AA_DIAG event=stock_startup_video_focus_sent\r\n");
    debug_number(L"I30_AA_DIAG guest_tick=", GetTickCount());
#endif
    return 1;
}

static uint8_t *put_varint(uint8_t *out, uint64_t value)
{
    while (value >= 128U) {
        *out++ = (uint8_t)(value | 128U);
        value >>= 7;
    }
    *out++ = (uint8_t)value;
    return out;
}

static int send_touch(Projection *video, unsigned action, unsigned x, unsigned y)
{
    if (action == I30_TOUCH_DOWN ? video->pointer_down : !video->pointer_down)
        return 1;
    uint32_t now = GetTickCount(), elapsed = now - video->last_tick;
    video->last_tick = now;
    video->touch_time += elapsed ? (uint64_t)elapsed * 1000U : 1U;
    uint8_t report[32] = {INPUT_REPORT >> 8, INPUT_REPORT & 255U, 8};
    uint8_t *length = put_varint(report + 3, video->touch_time);
    *length++ = 0x1a;
    uint8_t *pointer = length + 3;
    length[1] = 0x0a;
    *pointer++ = 8;
    pointer = put_varint(pointer, x);
    *pointer++ = 16;
    pointer = put_varint(pointer, y);
    *pointer++ = 24;
    *pointer++ = 0; /* Single pointer ID. */
    length[2] = (uint8_t)(pointer - (length + 3));
    *pointer++ = 16;
    *pointer++ = 0; /* Action index. */
    *pointer++ = 24;
    *pointer++ = (uint8_t)(action - I30_TOUCH_DOWN);
    *length = (uint8_t)(pointer - (length + 1));
    if (!video->wire->send(video->wire->context, INPUT_CHANNEL, 0, report, (unsigned)(pointer - report)))
        return 0;
#ifdef OASIS_AUDIO50
    o50(7, 1, action, 0);
#endif
    video->pointer_down = action != I30_TOUCH_UP;
    video->x = x;
    video->y = y;
    return 1;
}

static int touch_window(Projection *video, unsigned request, uint32_t *result)
{
    return SendMessageTimeout(video->window, I30_TOUCH_MESSAGE, request, 0, 0, 100, result) != 0;
}

static int reset_pointer(Projection *video)
{
#ifdef OASIS_DEV48
    /* Never put a phone release behind a second wait on an unresponsive
     * OEM window. Disable capture even if the protected send failed. */
    int released = send_touch(video, I30_TOUCH_UP, video->x, video->y);
#endif
    if (video->touch_enabled) {
        uint32_t result;
        touch_window(video, I30_TOUCH_DISABLE, &result);
        video->touch_enabled = 0;
    }
    video->touch_timeouts = 0;
#ifdef OASIS_DEV48
    return released;
#else
    return send_touch(video, I30_TOUCH_UP, video->x, video->y);
#endif
}

#ifdef OASIS_GRACE19
static int local_exit_pending(Projection *video)
{
    return video->local_exit && WaitForSingleObject(video->local_exit,0) == 0;
}

static int send_local_exit(Projection *video)
{
    static const uint8_t request[] = {0, GOODBYE, 8, 1}; /* USER_SELECTION */
#ifdef I30_VIDEO_WORKER
    /* The request can race the end of poll_projection. Do not terminate
       between a still-owned slot and its normal completion. */
    if (video->worker.pending)
        return 1;
#endif
    if (video->goodbye_sent)
        return GetTickCount() - video->goodbye_start < 500U;
    video->goodbye_start = GetTickCount();
    /* Return local wave devices before an input release or GOODBYE can
       block on USB. The UI handles hiding its projection window. */
#ifdef I30_CE_WAVE_CAPTURE
    stop_microphone(video);
#endif
#ifdef I30_CE_WAVE_NATIVE
    release_audio(video);
#endif
    if (!reset_pointer(video) ||
        !video->wire->send(video->wire->context,0,0,request,sizeof(request)))
        return 0;
    video->goodbye_sent = 1;
    OutputDebugStringW(L"OASIS local GOODBYE sent.\r\n");
    FIELD_EVENT(video,"local_goodbye",1,0);
    return 1;
}

/* The transport still holds the existing Gate. Keep an immediate sibling
   interface callback out until the UI cancels this closing listener. */
static void retire_local_listener(Projection *video)
{
    CE_HANDLE gate = CreateEventW(0, 1, 0, I30_AA_GATE);
    if (gate) {
        int retired = GetLastError() == 183U && SetEvent(gate);
        FIELD_EVENT(video, "local_retired", retired, 0);
        (void)retired;
        CloseHandle(gate);
    }
    (void)video;
}
#endif

static int poll_touch(void *opaque)
{
    Projection *video = opaque;
#ifdef OASIS_GRACE19
    if (local_exit_pending(video)) {
#ifdef OASIS_EXIT55
        if (!video->goodbye_sent) o50(17,0,1,0);
#endif
        return send_local_exit(video);
    }
#endif
    if (!video->input_bound)
        return 1;
    if (video->state != STREAMING || video->granted_focus != PROJECTED
#ifdef OASIS_OWNER54
        || !video->input_picture || i30_projection_surface() != video->window
#elif defined(OASIS_COMPACT54)
        || !video->resume_picture || i30_projection_surface() != video->window
#endif
       )
        return reset_pointer(video);
    uint32_t now = GetTickCount(), sample;
    if ((int32_t)(now - video->next_poll) < 0)
        return 1;
    video->next_poll = now + 20U;
    if (!video->touch_enabled) {
        video->touch_enabled = touch_window(video, I30_TOUCH_ENABLE, &sample) && sample;
        if (!video->touch_enabled)
            return 1;
    }
    for (unsigned i = 0; i < 4; ++i) {
        if (!touch_window(video, I30_TOUCH_READ, &sample)) {
            /* A busy OEM UI thread can miss one poll during a legitimate hold. */
            if (++video->touch_timeouts == 3 || i30_projection_surface() != video->window)
                return reset_pointer(video);
            break;
        }
        video->touch_timeouts = 0;
        if (sample == I30_TOUCH_EMPTY)
            break;
#ifdef OASIS_DEV47
        if (i30_projection_surface() != video->window)
            return reset_pointer(video);
#endif
        if (sample == I30_TOUCH_RESET) {
            if (!send_touch(video, I30_TOUCH_UP, video->x, video->y))
                return 0;
            continue;
        }
        unsigned action = I30_TOUCH_ACTION(sample), x = I30_TOUCH_X(sample), y = I30_TOUCH_Y(sample);
        if (action >= I30_TOUCH_DOWN && action <= I30_TOUCH_MOVE && x < I30_VIDEO_WIDTH && y < I30_VIDEO_HEIGHT &&
            !send_touch(video, action, x, y))
            return 0;
#ifdef OASIS_PC_RESERVE205
        /* A second synchronous touch read can consume the rest of a
         * refused guidance write's deadline. Leave unread samples in
         * the owner queue and return to the normal projection pump. */
        if (video->external91 && video->busy_deadline) break;
#endif
    }
    return 1;
}

static int input_message(Projection *video, unsigned flags, unsigned code, const uint8_t *message, unsigned length)
{
    const I30SecureChannel *wire = video->wire;
    if (flags == CONTROL) {
        if (code == CLOSE) {
            int released = reset_pointer(video);
            video->input_open = video->input_bound = 0;
            return released;
        }
        uint32_t priority = 0, service = 0;
        if (code != OPEN || video->input_open || fields(message + 2, length - 2, &priority, &service) != 3 ||
            service != INPUT_CHANNEL)
            return 0;
        const uint8_t accepted[] = {0, 8, 8, 0};
        video->input_open = 1;
        return wire->send(wire->context, INPUT_CHANNEL, CONTROL, accepted, sizeof(accepted));
    }
    if (flags || !video->input_open)
        return 0;
    if (code == INPUT_FEEDBACK)
        return 1;
    if (code != KEY_BINDING || !reset_pointer(video))
        return 0;
    video->input_bound = length == 2 || (length == 4 && message[2] == 0x0a && !message[3]);
    video->next_poll = GetTickCount();
    uint8_t reply[13] = {KEY_BINDING_RESPONSE >> 8, KEY_BINDING_RESPONSE & 255U, 8};
    /* No hardware keys are advertised. Reply STATUS_KEYCODE_NOT_BOUND to nonempty requests. */
    uint8_t *end = put_varint(reply + 3, video->input_bound ? 0 : (uint64_t)-18);
    return wire->send(wire->context, INPUT_CHANNEL, 0, reply, (unsigned)(end - reply));
}

#ifdef I30_PROJECTION_NIGHT_SENSOR
static int sample_night_mode(Projection *video, int initial)
{
    uint32_t now = GetTickCount();
    if (!initial && (int32_t)(now - video->next_night_sample) < 0)
        return 1;
    video->next_night_sample = now + 1000U;
    CeLocalTime time;
    GetLocalTime(&time);
    /* This display mode uses the local clock from 18:00 to 06:00. */
    int night = time.hour >= 18U || time.hour < 6U;
#ifdef OASIS_ILLUMINATION53
#if !defined(I30_VIRTUAL_LCD_BENCH) || defined(I30_DEVICE_BUILD)
#error OASIS_ILLUMINATION53 requires the isolated projection bench
#endif
    /* PC trial only. An owner must supply a fresh snapshot. A default zero
     * from another process's uninitialised LibSystem is not a daylight event. */
    extern int oasis53_illumination(void);
    int illumination = oasis53_illumination();
    if (illumination == 0 || illumination == 1)
        night = illumination;
#endif
    if (!initial && video->night_mode == night)
        return 1;
    const uint8_t event[] = {SENSOR_EVENT >> 8, SENSOR_EVENT & 255U, 0x52, 2, 8, (uint8_t)night};
    if (!video->wire->send(video->wire->context, SENSOR_CHANNEL, 0, event, sizeof(event)))
        return 0;
    /* Suppress duplicates only after the channel has accepted the value. */
    video->night_mode = night;
    return 1;
}

static int sensor_message(Projection *video, unsigned flags, unsigned code,
                          const uint8_t *message, unsigned length)
{
    const I30SecureChannel *wire = video->wire;
    if (flags == CONTROL) {
        if (code == CLOSE) {
            video->sensor_open = video->sensor_subscribed = 0;
            return 1;
        }
        uint32_t priority = 0, service = 0;
        if (code != OPEN || video->sensor_open ||
            fields(message + 2, length - 2, &priority, &service) != 3 || service != SENSOR_CHANNEL)
            return 0;
        const uint8_t accepted[] = {0, 8, 8, 0};
        video->sensor_open = 1;
        return wire->send(wire->context, SENSOR_CHANNEL, CONTROL, accepted, sizeof(accepted));
    }
    if (flags || !video->sensor_open || code != SENSOR_START)
        return 0;
    uint32_t type = 0, period = 0;
    const int request = fields(message + 2, length - 2, &type, &period);
    if (request < 0 || !(request & 1))
        return 0;
    uint8_t reply[13] = {SENSOR_STARTED >> 8, SENSOR_STARTED & 255U, 8};
    int supported = type == I30_PROJECTION_NIGHT_MODE;
    uint8_t *end = put_varint(reply + 3, supported ? 0 : (uint64_t)-9);
    if (!wire->send(wire->context, SENSOR_CHANNEL, 0, reply, (unsigned)(end - reply)))
        return 0;
    if (!supported)
        return 1;
    if (!sample_night_mode(video, 1))
        return 0;
    video->sensor_subscribed = 1;
    return 1;
}

#endif

#ifdef I30_UI_CONFIG_EXPERIMENT
static int send_ui_config_request(const I30SecureChannel *wire, Projection *video)
{
    uint8_t message[128];
    I30UiConfig config;
    unsigned size;
    i30_uiconfig_experiment_default(&config);
    size = i30_uiconfig_encode(message, sizeof(message), UPDATE_UI_CONFIG_REQUEST, &config);
    if (!size || !wire->send(wire->context, VIDEO_CHANNEL, 0, message, size))
        return 0;
    video->ui_config_requested = 1;
    OutputDebugStringW(L"i30 CE UI config update request sent.\r\n");
    return 1;
}

static void receive_ui_config_reply(Projection *video, const uint8_t *message, unsigned length)
{
    if (length < 2 || message[0] != (unsigned)(UPDATE_UI_CONFIG_REPLY >> 8) ||
        message[1] != (unsigned)(UPDATE_UI_CONFIG_REPLY & 255U) ||
        !i30_uiconfig_decode(message + 2, length - 2, &video->ui_config_reply)) {
        OutputDebugStringW(L"i30 CE UI config update reply rejected.\r\n");
        return;
    }
    OutputDebugStringW(L"i30 CE UI config update reply received.\r\n");
}
#endif

#ifdef I30_CE_WAVE_NATIVE
 #ifdef I30_SHARED_AUDIO
static void stop_shared_audio(Projection *video, unsigned mask)
{
#ifdef OASIS_LC50
    if (mask & 1u) lc50_stop(&video->lc);
#endif
    I30TrialChannels *channels = video->shared_audio;
#ifdef OASIS_PROMPT_GAP
    video->gap_end = 0;
#ifdef OASIS_A009
    video->mixed_started = 0;
#endif
#endif
    if (channels) {
#ifdef OASIS_PUBLISH66
        if (mask & 1U)
            o50(85,4,channels->media_head,channels->pending[0]);
#endif
#ifdef OASIS_RING95
        video->waiting_header95 = NULL;
        if ((mask & 2U) && video->waited_header95) {
            video->waited_header95=0;
            OutputDebugStringW(L"O95 ring waited.\r\n");
        }
#endif
        i30_trial_channels_stop(channels, mask);
#ifdef OASIS_PUBLISH66
        if (mask & 1U)
            o50(86,4,channels->media_head,channels->pending[0]);
#endif
#ifdef OASIS_JOIN_20
        video->pair_until = 0;
        video->missed_prompt = 0;
#endif
        if (!channels->audio.queue.used[0] && !channels->audio.queue.used[1] &&
            !channels->pending[0] && !channels->pending[1]) {
            video->shared_audio_due = 0;
            video->busy_deadline = 0;
        }
    }
    if ((mask & 1U) && video->audio_state == STREAMING)
        video->audio_state = CONFIGURED;
    if ((mask & 2U) && video->guidance_state == STREAMING)
        video->guidance_state = CONFIGURED;
}
 #endif
static BOOL still_owns_playback(void *context)
{
    Projection *video = context;
    if (!video->audio_focused || !video->window) return 0;
    if (i30_projection_surface() == video->window) return 1;
#if defined(I30_SHARED_PREEMPT) && (defined(I30_DEVICE_BUILD) || defined(OASIS_SW_COPY173) || \
                                   defined(OASIS_REACQUIRE182))
    /* Permission can disappear during the PCM copy. Only this local check
     * can classify the loss. A matching driver error is not a camera event.
     * Release the lease after the mixer has unwound the output ticket. */
    if (video->usb_audio && video->shared_audio && video->shared_audio->audio.output_in_progress)
        video->output_preempted = 1;
#ifdef I30_GAP_LEASE
    if (video->gap_lease == GAP_SUBMITTING)
        video->gap_lease = GAP_REVOKED;
#endif
#endif
    return 0;
}

static MMRESULT submit_pcm(Projection *video, const uint8_t *pcm, DWORD size)
{
    I30Playback *out = video->audio_output;
    if (!out || !still_owns_playback(video))
        return MMSYSERR_ALLOCATED;
    out->can_submit = still_owns_playback;
    out->submit_context = video;
#ifdef OASIS_STAGE64
    o50(72,4,0,size);
#endif
#if (defined(OASIS_AUDIO50) && OASIS_AUDIO50 == 1) || defined(OASIS_NULL64)
    /* Retain acquisition, focus, mixer, pacing, ACK and teardown. Only
     * replace submission, including any resulting slot backpressure. */
    MMRESULT result = pcm && size && size <= I30_PLAYBACK_BYTES ? MMSYSERR_NOERROR : MMSYSERR_ALLOCATED;
    o50(6, 4, result, size);
#else
    MMRESULT result = i30_playback_write(out, pcm, size);
#endif
#ifdef OASIS_STAGE64
    o50(73,4,result,size);
#endif
    out->can_submit = NULL;
    out->submit_context = NULL;
    return result;
}

static int release_audio_output(Projection *video)
{
#ifdef OASIS_RING95
    video->waiting_header95=NULL;
#endif
    video->audio_used = 0;
#ifdef OASIS_PC_IDLE191
    video->guide_stopped191 = 0;
#endif
#ifdef I30_PCM_BACKPRESSURE
    if (video->held_pcm) {
        LocalFree(video->held_pcm);
        video->held_pcm = 0;
    }
#endif
    if (video->audio_block) {
        LocalFree(video->audio_block);
        video->audio_block = 0;
    }
    if (video->audio_output) {
#if defined(OASIS_ROUTE77) && !defined(OASIS_LEASE78)
        /* Retire the lease before close. A failed close is not proof of silence. */
        clear61(&video->wave77);
#endif
        MMRESULT result = i30_playback_release(video->audio_output);
#ifdef OASIS_ROUTE77
        if (result != MMSYSERR_NOERROR) retire_monitor77(video);
#ifdef OASIS_LEASE78
        /* Release can block. Keep the observer's lease until it returns.
         * Invalidate observation first on failure, then retire the event. */
        clear61(&video->wave77);
#endif
#endif
#ifdef OASIS_MEDIA_REJOIN
        video->close_pending = result != MMSYSERR_NOERROR;
#endif
        if (result != MMSYSERR_NOERROR)
            OutputDebugStringW(L"i30 CE playback close pending; retaining wave buffers.\r\n");
        FIELD_EVENT(video, "waveout_close", result, 0);
        video->audio_output = 0;
        return result == MMSYSERR_NOERROR;
    }
    return 1;
}

#ifdef I30_FIELD_ACCEL_DETAIL
/* A grant, a START and a playable buffer are distinct. Never synthesize
 * focus or PLAY. Keep the original grant time across repeated requests. */
static void check_music_start(Projection *video)
{
    if (!video->music_wait)
        return;
    if (!video->audio_focused || video->audio_state == STREAMING ||
        i30_projection_surface() != video->window) {
        video->music_wait = 0;
        return;
    }
    const uint32_t elapsed = GetTickCount() - video->music_wait_tick;
    if (elapsed >= 1000U) {
        video->music_wait = 0;
        FIELD_EVENT(video, "music_wait_start", video->audio_state, elapsed);
    }
}
#endif

static void release_audio(Projection *video)
{
#ifdef OASIS_PC_RESERVE205
    video->guide_handoff = GUIDE_NONE;
#endif
#ifdef I30_SHARED_AUDIO
    if (video->usb_audio) {
        /* A phone can already have serialized several music packets
         * when we revoke focus. The old media session can no longer play. */
        I30TrialChannels *c = video->shared_audio;
        if (c && video->audio_focused) {
            if (video->audio_state == STREAMING
#ifndef OASIS_MEDIA_BURST
                && !c->pending[I30_MIX_MEDIA]
#endif
            )
                video->revoked_inflight |= 1U;
            if (video->guidance_state == STREAMING && !c->pending[I30_MIX_GUIDANCE])
                video->revoked_inflight |= 2U;
        }
        stop_shared_audio(video, 3U);
    }
#endif
#ifdef I30_FIELD_ACCEL_DETAIL
    video->music_wait = 0;
#endif
#ifdef OASIS_RETIRE56
    if (video->audio_focused) video->lost_music_focus = 1;
#endif
    video->audio_focused = 0;
    release_audio_output(video);
}

#ifdef I30_PCM_BACKPRESSURE
static int audio_credit(Projection *video);
/* On loss, return the one consumed credit only after dropping the retained
 * bytes. STOP/CLOSE invalidate the stream and must never ACK a new session. */
static int revoke_audio_credit(Projection *video)
{
    int pending = video->held_pcm != 0 && video->audio_state == STREAMING;
    release_audio(video);
    return !pending || audio_credit(video);
}
#endif

static int lose_audio_focus(Projection *video)
{
#ifdef I30_PCM_BACKPRESSURE
    if (!revoke_audio_credit(video))
        return 0;
#else
    release_audio(video);
#endif
#ifdef OASIS_FOCUS57
    /* AAP transient loss only for a stock display interruption. Never
     * convert congestion, decoder failure or a peer release into PLAY. */
    const unsigned temporary = video->restore_focus && !video->close_pending;
    video->media_grant = 0;
    if (!temporary) video->restore_focus = 0;
    const uint8_t loss[] = {0,19,8,temporary ? 5 : 3,16,1};
    o50(19,4,loss[3],1);
#else
    const uint8_t loss[] = {0, 19, 8, 3, 16, 1};
#endif
    return video->wire->send(video->wire->context, 0, 0, loss, sizeof(loss));
}

static int retire_preempted_audio(Projection *video)
{
#ifdef OASIS_MEDIA_REJOIN
    /* Repeated rear entry during regrant must drop the output handle and
     * old echo again, but must not lose the still-open media session. */
    int resuming = video->resume_phase != RESUME_OFF && video->audio_state == CONFIGURED &&
                   (video->revoked_inflight & 1U) && video->audio_session == video->paused_session;
    int playing = video->usb_audio && video->shared_audio && video->audio_output &&
                  (video->audio_state == STREAMING || resuming);
#ifdef OASIS_FOCUS57
    video->restore_focus = playing && video->media_grant && video->audio_focused &&
        video->requested_focus == PROJECTED && !video->goodbye_sent && video->window &&
        i30_projection_surface() != video->window;
#endif
    video->resume_phase = RESUME_OFF;
    video->resume_picture = 0;
    if (!lose_audio_focus(video)) return 0;
    if (playing && !video->close_pending && (video->revoked_inflight & 1U)) {
        video->paused_session = video->audio_session;
        video->resume_phase = RESUME_PAUSED;
    }
    return 1;
#else
    return lose_audio_focus(video);
#endif
}

static int yield_preempted_audio(Projection *video)
{
    if (!video->audio_focused || i30_projection_surface() == video->window) return 1;
    return retire_preempted_audio(video);
}

#if defined(OASIS_COMBINED95) && (!defined(OASIS_NAVI95) || !defined(OASIS_PRIME95) || defined(I30_DEVICE_BUILD))
#error PC combined focus requires the guarded navigation and WaveOut trials
#endif

static int audio_focus(Projection *video, const uint8_t *message, unsigned length)
{
    uint32_t request = 0, ignored = 0;
    const int present = fields(message + 2, length - 2, &request, &ignored);
#ifdef OASIS_NAVI95
#if defined(I30_DEVICE_BUILD) || !defined(OASIS_READY95) || !defined(OASIS_EXTERNAL91) || !defined(OASIS_FOCUS57) || defined(OASIS_GAIN74)
#error Navigation focus trial is limited to the PC52 external audio queue
#endif
    /* Remember the pre-request state. Acquiring WaveOut below cannot by
     * itself establish a previous BT media grant. Never send a play key. */
    const int navigation95 = present == 1 && request == 3U && video->external91 &&
        video->usb_audio && video->playback && video->audio_focused && video->audio_output &&
        video->media_grant && video->guidance_state == CONFIGURED &&
        video->state == STREAMING && video->rendered && video->input_picture &&
        video->granted_focus == PROJECTED && video->requested_focus == PROJECTED &&
        !video->await_restart_picture && !video->stock_focus_pending &&
        !video->close_pending && !video->goodbye_sent && !video->output_preempted &&
#ifdef I30_CE_WAVE_CAPTURE
        !video->mic_active && !video->mic_pending &&
#endif
        video->window && i30_projection_surface() == video->window;
#endif
#if defined(OASIS_PEER70) && (defined(I30_DEVICE_BUILD) || !defined(OASIS_RESUME61) || !defined(OASIS_FOCUS57))
#error PC peer resume requires strict session and picture guards
#endif
#if defined(OASIS_DRAIN_TRIAL) || defined(OASIS_PEER70)
    /* A phone can release focus after START, before sending any music.
     * Retain only that session identity. Require a fresh gain AND the
     * existing matching transport echo before permitting any output. */
    const int peer_pause = present == 1 && request == 4U && video->usb_audio &&
        video->audio_focused && video->audio_output && video->shared_audio &&
        video->audio_state == STREAMING && video->state == STREAMING &&
        video->rendered && !video->await_restart_picture &&
        video->granted_focus == PROJECTED && video->window &&
        i30_projection_surface() == video->window;
#endif
#ifdef OASIS_PC_PACKET196
    /* A completed USB prompt can return WaveOut while its logical grant
     * remains valid. The peer's next BT-only request must not reacquire
     * that idle device. A subsequent guide START opens it under the
     * original foreground and ownership checks. Never synthesize PLAY. */
    const I30TrialChannels *prior=video->shared_audio;
    const int idle_split = present==1 && video->external91 && video->usb_audio &&
        video->playback && !video->audio_output &&
        !video->guide_stopped191 && !video->output_preempted &&
        !video->close_pending && !video->goodbye_sent && !video->busy_deadline &&
        (video->guidance_state==CONFIGURED
#ifdef OASIS_PC_RESERVE205
         /* CLOSE returns the guide channel to ADVERTISED. A completed
          * split session still has its shared queue below. The initial
          * advertisement has no queue, so cannot qualify. A future guide
          * still requires OPEN, SETUP, START and a new device lease. */
         || (video->guidance_state==ADVERTISED && !video->revoked_inflight)
#endif
        ) && video->audio_state!=STREAMING &&
        video->state==STREAMING && video->rendered && video->input_picture &&
        video->requested_focus==PROJECTED && video->granted_focus==PROJECTED &&
        !video->await_restart_picture && !video->stock_focus_pending &&
        prior && prior->split_credit195 && !prior->ack_failed && !prior->tail_armed &&
        !prior->pending[0] && !prior->pending[1] && !prior->audio.streaming[1] &&
        !prior->audio.output_in_progress && !prior->audio.output_blocked &&
        !prior->audio.queue.active && !prior->audio.queue.used[0] && !prior->audio.queue.used[1] &&
        video->window;
#ifdef OASIS_PC_RESERVE205
    /* A phone may explicitly release focus between guide STOP and BT
     * music. Remember only a clean, already returned guide device. This
     * is not a grant. Consume the hint on the very next request, and
     * require a new foreground check both here and at guide START. */
    const int idle_release = idle_split && request==4U && video->audio_focused &&
        !video->revoked_inflight && i30_projection_surface()==video->window;
    const int retained200 = idle_split && request==1U && (video->audio_focused ||
        (video->guide_handoff==GUIDE_RETURNED && !video->revoked_inflight));
    video->guide_handoff = GUIDE_NONE;
#else
    const int retained200 = idle_split && request==1U && video->audio_focused;
#endif
#else
    const int retained200 = 0;
#endif
    if (video->usb_audio && video->playback && present > 0 && (present & 1) && request >= 1U && request <= 3U &&
        i30_projection_surface() == video->window) {
        if (!video->audio_output && !retained200) {
#ifdef OASIS_PC_RESERVE205
            video->audio_output = video->external91 ? i30_playback_acquire_guide() : i30_playback_acquire();
#else
            video->audio_output = i30_playback_acquire();
#endif
#ifdef OASIS_ROUTE77
            wave_lease77(video);
#endif
            /* Stock UI may have preempted projection while opening WaveOut. */
            if (video->audio_output && i30_projection_surface() != video->window)
                release_audio(video);
#if defined(I30_SHARED_PREEMPT) && (defined(I30_DEVICE_BUILD) || defined(OASIS_REACQUIRE182))
            /* The cancelled ticket belonged to the previous WaveOut lease.
             * Clear its latch only after a new open survives the foreground
             * check. Never change the pre-request eligibility of this grant. */
            else if (video->audio_output && video->window)
                video->output_preempted = 0;
#endif
        }
        /* STOP can retain focus but return the device. Recheck the lease. */
        video->audio_focused = video->audio_output != NULL || retained200;
    } else {
#ifdef I30_PCM_BACKPRESSURE
        if (!revoke_audio_credit(video))
            return 0;
#else
        release_audio(video);
#endif
#ifdef OASIS_PC_RESERVE205
        video->guide_handoff = idle_release ? GUIDE_RETURNED : GUIDE_NONE;
#endif
    }
#if defined(OASIS_DRAIN_TRIAL) || defined(OASIS_PEER70)
    if (peer_pause
#ifdef OASIS_PEER70
        && video->media_grant && video->input_picture && !video->goodbye_sent &&
        video->requested_focus == PROJECTED
#endif
        && (video->revoked_inflight & 1U) && !video->close_pending &&
        i30_projection_surface() == video->window) {
        video->paused_session = video->audio_session;
        video->resume_phase = RESUME_PAUSED;
        video->resume_picture = 1;
    }
#endif
#ifdef OASIS_GAIN74
#if defined(I30_DEVICE_BUILD) || !defined(OASIS_GUIDE60) || !defined(OASIS_LATE71)
#error Paired PC comparison requires the guidance-only profile
#endif
    /* No USB media service. Compare a normal GAIN response only after
     * the same foreground and output checks. Never synthesize a request. */
    const uint8_t reply[] = {0, 19, 8, video->audio_focused ? (request == 1U ? 1U : 2U) : 3U, 16, 0};
#elif defined(OASIS_NAVI95)
    /* The peer's navigation-only request is distinct from a generic
     * transient one. Keep the existing refusal and release paths. */
#ifdef OASIS_COMBINED95
    /* Respond to the peer's navigation request over its existing BT media
     * grant. Do not create a media-only lease or send a transport command.
     * Generic transient requests still use the existing response. */
    const unsigned navigation_reply95 = 1U;
#else
    const unsigned navigation_reply95 = 7U;
#endif
    const uint8_t reply[] = {0, 19, 8, video->audio_focused ?
        (request == 1U ? 6U : navigation95 ? navigation_reply95 : 2U) : 3U, 16, 0};
    if (video->external91 && video->audio_focused)
        OutputDebugStringW(request == 1U ? L"O95 focus media.\r\n" :
                           request == 2U ? L"O95 focus transient.\r\n" :
#ifdef OASIS_COMBINED95
                           navigation95 ? L"O95 focus combined.\r\n" : L"O95 focus fallback.\r\n");
#else
                           navigation95 ? L"O95 focus navigation.\r\n" : L"O95 focus fallback.\r\n");
#endif
#else
    const uint8_t reply[] = {0, 19, 8, video->audio_focused ? (request == 1U ? 6U : 2U) : 3U, 16, 0};
#endif
#ifdef OASIS_RETIRE56
    if (video->audio_focused) video->lost_music_focus = 0;
#ifdef OASIS_FOCUS57
    /* A subsequent phone request always supersedes our suspended lease. */
    video->restore_focus = 0;
    video->media_grant = reply[3] == 6U;
#endif
#endif
#ifdef OASIS_EXTERNAL91
    if (video->external91)
        OutputDebugStringW(request == 4U ? L"O91 focus release.\r\n" :
            reply[3] == 3U ? L"O91 focus denied.\r\n" : L"O91 focus granted.\r\n");
#endif
    FIELD_EVENT(video, "aa_audio_focus", request, reply[3]);
#ifdef OASIS_MEDIA_REJOIN
    if (video->resume_phase != RESUME_OFF) {
        if (reply[3] != 6U)
            video->resume_phase = RESUME_PAUSED;
        else if (video->resume_phase == RESUME_PAUSED)
            video->resume_phase = RESUME_GRANTED;
    }
#endif
#ifdef OASIS_PEER70
    o50(97,4,video->resume_phase,reply[3]);
#endif
#ifdef I30_FIELD_ACCEL_DETAIL
    int sent = video->wire->send(video->wire->context, 0, 0, reply, sizeof(reply));
    if (!sent || reply[3] != 6U || video->audio_state == STREAMING || !video->diag || !video->diag->file) {
        video->music_wait = 0;
    } else if (!video->music_wait) {
        video->music_wait_tick = GetTickCount();
        video->music_wait = 1;
    }
    return sent;
#else
    return video->wire->send(video->wire->context, 0, 0, reply, sizeof(reply));
#endif
}

#ifdef I30_PCM_BACKPRESSURE
static int audio_credit(Projection *video)
{
    uint8_t ack[10] = {0x80, 4, 8};
    uint8_t *end = put_varint(ack + 3, video->audio_session);
    *end++ = 16;
    *end++ = 1;
    return video->wire->send(video->wire->context, I30_PROJECTION_AUDIO_CHANNEL, 0, ack, (unsigned)(end - ack));
}

/* One busy slot plus the remainder of the current TLS audio message. Do not
 * spin on WaveOut, retain borrowed TLS memory or grant an extra credit. */
static int pump_audio_credit(Projection *video)
{
    if (!video->held_pcm)
        return 1;
    if (GetTickCount() - video->held_since >= 250U ||
        !video->audio_focused || !video->audio_output || i30_projection_surface() != video->window)
        return lose_audio_focus(video);
    MMRESULT rc = submit_pcm(video, video->held_pcm + video->held_offset,
                                     I30_PLAYBACK_BYTES);
    if (rc == WAVERR_STILLPLAYING)
        return 1;
    if (rc != MMSYSERR_NOERROR)
        return lose_audio_focus(video);
    I30_FIELD_COUNT(video->diag, pcm_queued, I30_PLAYBACK_BYTES);
    video->held_offset += I30_PLAYBACK_BYTES;
    unsigned remaining = video->held_size - video->held_offset;
    if (remaining >= I30_PLAYBACK_BYTES)
        return 1;
    if (remaining) {
        if (!video->audio_block)
            video->audio_block = LocalAlloc(0, I30_PLAYBACK_BYTES);
        if (!video->audio_block)
            return lose_audio_focus(video);
        memcpy(video->audio_block, video->held_pcm + video->held_offset, remaining);
        video->audio_used = remaining;
    }
    LocalFree(video->held_pcm);
    video->held_pcm = 0;
    return audio_credit(video);
}
#endif

#ifdef I30_SHARED_AUDIO
#define SHARED_AUDIO_PERIOD_MS 20U
#if defined(OASIS_CARRY93) && !defined(OASIS_PROMPT92)
#error PC prompt cadence requires the external-only bounded guidance trial
#endif
#ifdef OASIS_PROMPT92
#if defined(I30_DEVICE_BUILD) || !defined(OASIS_EXTERNAL91) || !defined(OASIS_RECLAIM59) || !defined(OASIS_PROMPT59)
#error Bounded guidance catch-up is confined to the PC external music trial
#endif
static int prompt_path92(const Projection *v, const I30TrialChannels *c)
{
    return v->external91 && v->usb_audio && v->guidance_state == STREAMING &&
        v->audio_state != STREAMING && !c->pending[0] && !c->audio.queue.used[0] &&
        !c->tail_armed;
}

#ifdef OASIS_STAGE95
#if defined(I30_DEVICE_BUILD) || !defined(OASIS_READY95) || !defined(OASIS_FLOW94)
#error Only the PC guidance experiment may stage an output block
#elif defined(OASIS_NINE135)
#if !defined(OASIS_SERIAL128) || !defined(OASIS_CLOSED117) || I30_PLAYBACK_SLOTS != 9
#error A nine-header ring requires the closed serial guidance output
#endif
#elif defined(OASIS_QUEUE132)
#if !defined(OASIS_SERIAL128) || !defined(OASIS_CLOSED117) || I30_PLAYBACK_SLOTS != 10
#error A ten-header ring requires the closed serial guidance output
#endif
#elif defined(OASIS_DEEP121)
#if !defined(OASIS_CLOSED117) || I30_PLAYBACK_SLOTS != 8
#error Eight headers require the closed guidance output
#endif
#elif I30_PLAYBACK_SLOTS != 4
#error Require four playback headers
#endif
#ifdef OASIS_DRAIN96
static const WAVEHDR *owned_prompt_header96(const Projection *v, const I30TrialChannels *c)
#else
static const WAVEHDR *prompt_header95(const Projection *v, const I30TrialChannels *c)
#endif
{
    const I30Playback *out=v->audio_output;
    if (!v->window || !v->audio_focused || v->output_preempted || v->goodbye_sent ||
        !out || !out->handle || out->closing || out->reset_done ||
        out->cursor>=I30_PLAYBACK_SLOTS || out->prepared!=(1U<<I30_PLAYBACK_SLOTS)-1U ||
        !c || v->shared_audio!=c || c->ack_failed || c->audio.output_in_progress ||
        c->audio.output_blocked || c->audio.queue.active || !c->audio.streaming[1] ||
        c->audio.session[1]!=v->guidance_session || !prompt_path92(v,c) ||
#ifndef OASIS_DRAIN96
        c->pending[1]<PROMPT_DEPTH59-1U ||
#endif
        c->pending[1]>PROMPT_DEPTH59 ||
        c->audio.queue.used[1]!=I30_MIX_BLOCK_BYTES) return NULL;
    return &out->slots[out->cursor];
}

#ifdef OASIS_DRAIN96
static const WAVEHDR *prompt_header95(const Projection *v, const I30TrialChannels *c)
{
    return c && c->pending[1]>=PROMPT_DEPTH59-1U ? owned_prompt_header96(v,c) : NULL;
}

#if !defined(OASIS_RETURNED96) || defined(I30_DEVICE_BUILD)
#error Serial drain checks are confined to the four-header PC guidance trial
#endif
/* No new permission to write. While draining below the pressure threshold,
 * an occupied slot would only cause a busy result. Preserve the ordinary
 * retry deadline, without starting a mixer ticket or advancing the cursor. */
static int draining_busy96(const Projection *v, const I30TrialChannels *c)
{
    if (!c || !c->pending[1] || c->pending[1]>=PROMPT_DEPTH59-1U ||
        v->waiting_header95 || v->priming95 || v->returned96) return 0;
    const WAVEHDR *head=owned_prompt_header96(v,c);
    return head && (head->dwFlags&(WHDR_PREPARED|WHDR_DONE|WHDR_INQUEUE))==
                   (WHDR_PREPARED|WHDR_INQUEUE) && i30_projection_surface()==v->window;
}
#endif

#ifdef OASIS_SLICE154
#if !defined(OASIS_LONG152) || !defined(OASIS_REFILL120) || defined(I30_DEVICE_BUILD)
#error Only the closed long guidance receiver may stage a short remainder
#endif
/* Only the unconsumed fraction after a successful 20 ms submission.
 * It cannot fill the empty mixer. The next packet supplies the balance.
 * The regular pump remains the sole owner of copies and ACKs. */
static int slice154(const Projection *v, const I30TrialChannels *c)
{
    return c && c->pending[1]==1U && c->length[1]==2048U &&
           c->guide_bytes==2048U && c->guide_head<PROMPT_DEPTH59 &&
           c->guide_size[c->guide_head]==2048U && c->offset[1]>2048U-640U &&
           c->offset[1]<2048U && !(c->offset[1]&1U) && !c->audio.resampler.phase &&
           !c->audio.queue.used[1] && !c->ack_failed && !c->audio.output_in_progress &&
           c->audio.streaming[1] && c->audio.session[1]==v->guidance_session &&
           v->audio_focused && v->audio_output && !v->goodbye_sent && !v->output_preempted &&
           prompt_path92(v,c) && v->window && i30_projection_surface()==v->window;
}
#endif

#ifdef OASIS_PRIME125
#if !defined(OASIS_COMMIT123) || !defined(OASIS_DRAIN96) || defined(I30_DEVICE_BUILD)
#error Requires the closed, ordered 20 ms guidance trial
#endif
/* Acknowledging only after submission leaves a single packet outstanding
 * on a one-credit peer. Permit one complete successor behind only
 * contiguous serial headers. Never reuse an unfinished slot.
 * Playback still revalidates the lease around the copy and ownership check. */
static int prime125(const Projection *v,const I30TrialChannels *c,uint64_t now)
{
    if (!owned_prompt_header96(v,c) || v->busy_deadline || v->waiting_header95 ||
        v->returned96 || v->priming95 || v->shared_audio_due<=now ||
        v->shared_audio_due-now>SHARED_AUDIO_PERIOD_MS || c->pending[1]!=1 ||
#ifdef OASIS_LONG152
#if !defined(OASIS_BOUNDARY151) || !defined(OASIS_SERIAL128)
#error Requires the serial ownership and ordered long-packet credit checks
#endif
        /* Full mixer already established by owned_prompt_header96. A
         * decoded block in the middle of an authenticated 2 KiB message
         * can use the same free serial header as a short prompt. Never
         * prime a partial sample, the tail timer or a second packet. */
        !((c->length[1]==640U && c->offset[1]==640U) ||
          (c->length[1]==2048U && c->offset[1] && c->offset[1]<=2048U &&
           !(c->offset[1]&1U) && c->guide_bytes==2048U &&
           c->guide_head<PROMPT_DEPTH59 && c->guide_size[c->guide_head]==2048U)) ||
        c->audio.resampler.phase ||
#else
        c->length[1]!=640U || c->offset[1]!=640U || c->audio.resampler.phase ||
#endif
        i30_projection_surface()!=v->window) return 0;
    const I30Playback *out=v->audio_output;
    unsigned queued=0;
    for (unsigned i=0;i<I30_PLAYBACK_SLOTS;++i) {
        const unsigned j=(out->cursor+I30_PLAYBACK_SLOTS-1U-i)%I30_PLAYBACK_SLOTS;
        const volatile WAVEHDR *slot=&out->slots[j];
        const unsigned state=slot->dwFlags&(WHDR_PREPARED|WHDR_DONE|WHDR_INQUEUE);
        const unsigned submitted=out->submitted_mask&(1U<<j);
        if (state==(WHDR_PREPARED|WHDR_INQUEUE)) {
#ifdef OASIS_SERIAL128
#if !defined(OASIS_DEEP121) || !defined(OASIS_CLOSED117) || (!defined(OASIS_QUEUE132) && I30_PLAYBACK_SLOTS != 8)
#error Isolated deep voice owner required
#endif
            /* Keep the preallocated ring and one packet per call.
             * The cursor itself must remain fresh or driver-completed.
             * A full ring still takes the original bounded retry path. */
            if (!submitted || i!=queued || j==out->cursor) return 0;
#else
            if (!submitted || i!=queued || j==out->cursor || queued==3U) return 0;
#endif
            ++queued;
        } else if (state!=(WHDR_PREPARED|WHDR_DONE) && (submitted || state!=WHDR_PREPARED))
            return 0;
    }
    return queued!=0;
}
#endif

/* At full USB pressure, hand a single complete successor to the actual
 * WaveOut ring behind its current block. The serial device still consumes
 * 20 ms per block. A live, prepared, completed header is mandatory.
 * Keep the preceding service deadline as the base for the next period. */
static int stage95(const Projection *v, const I30TrialChannels *c, uint64_t now)
{
    const I30Playback *out=v->audio_output;
    if (v->busy_deadline || !prompt_header95(v,c) || c->pending[1]!=PROMPT_DEPTH59 ||
        v->shared_audio_due<=now || v->shared_audio_due-now>SHARED_AUDIO_PERIOD_MS) return 0;
    const unsigned mask=WHDR_DONE|WHDR_PREPARED|WHDR_INQUEUE;
    const unsigned tail=(out->cursor+I30_PLAYBACK_SLOTS-1U)%I30_PLAYBACK_SLOTS;
    for (unsigned i=0;i<I30_PLAYBACK_SLOTS;++i) {
        const unsigned state=out->slots[i].dwFlags&mask;
#ifdef OASIS_PRIME95
        /* The previous two headers can still be in order on a serial
         * endpoint. Require both this and the next header to be free. */
        if (i==(tail+I30_PLAYBACK_SLOTS-1U)%I30_PLAYBACK_SLOTS &&
            state==(WHDR_PREPARED|WHDR_INQUEUE)) continue;
#endif
        const unsigned want=WHDR_PREPARED|(i==tail ? WHDR_INQUEUE : WHDR_DONE);
        if (state!=want) return 0;
    }
    return 1;
}
#endif

#ifdef OASIS_RING95
#if !defined(OASIS_PRIME95) || defined(I30_DEVICE_BUILD)
#error Admission by header state is confined to the PC four-slot prompt trial
#endif
/* One serial sink, one output owner. A still-queued header cannot accept
 * PCM. Do not create a mixer ticket just to have ce_wave reject it. Only
 * the same unsubmitted head can resume normal cadence on actual completion. */
static int same_header95(const Projection *v, const WAVEHDR *head)
{
    return head && v->waiting_header95==head && v->waiting_window95==v->window &&
           v->waiting_session95==v->guidance_session;
}
#endif

#ifdef OASIS_START96
#if defined(I30_DEVICE_BUILD) || !defined(OASIS_RING95)
#error First guidance block experiment needs the PC four-header owner checks
#endif
/* The mixer already holds 20 ms of validated speech. If the serial sink is
 * entirely idle there is no preceding block to wait for. This only chooses
 * the first due point. The normal owner, WaveOut and ACK paths still run. */
static int start_prompt96(const Projection *v, const I30TrialChannels *c)
{
    const I30Playback *out=v->audio_output;
    if (!v->window || !v->audio_focused || v->output_preempted || v->goodbye_sent ||
        v->shared_audio_due || v->busy_deadline || v->waiting_header95 ||
        !out || !out->handle || out->closing || out->reset_done ||
        out->cursor>=I30_PLAYBACK_SLOTS || out->prepared!=(1U<<I30_PLAYBACK_SLOTS)-1U ||
        !c || v->shared_audio!=c || c->ack_failed || c->audio.output_in_progress ||
        c->audio.output_blocked || c->audio.queue.active || !c->audio.streaming[1] ||
        c->audio.session[1]!=v->guidance_session || !prompt_path92(v,c) ||
        c->pending[1]!=1 || c->audio.queue.used[1]!=I30_MIX_BLOCK_BYTES) return 0;
    for (unsigned i=0;i<I30_PLAYBACK_SLOTS;++i)
        if ((out->slots[i].dwFlags & (WHDR_PREPARED|WHDR_INQUEUE))!=WHDR_PREPARED)
            return 0;
    return i30_projection_surface()==v->window;
}
#endif

#ifdef OASIS_AHEAD96
#ifndef OASIS_START96
#error Run the first-block ownership checks before preloading a second serial header
#endif
/* A queued tail can consume an extra full block in sequence. Require two
 * completed slots and reject any out-of-order or ambiguous header state. */
static int ahead96(const Projection *v, const I30TrialChannels *c, uint64_t now)
{
    if (v->busy_deadline || !prompt_header95(v,c) || v->waiting_header95 ||
        v->shared_audio_due<=now || v->shared_audio_due-now>2U*SHARED_AUDIO_PERIOD_MS ||
        i30_projection_surface()!=v->window) return 0;
    const I30Playback *out=v->audio_output;
    const unsigned mask=WHDR_DONE|WHDR_PREPARED|WHDR_INQUEUE;
    const unsigned ready=WHDR_DONE|WHDR_PREPARED;
    const unsigned queued=WHDR_INQUEUE|WHDR_PREPARED;
    /* Only the two immediately preceding headers may still be queued. */
#ifdef OASIS_DEEP121
    for (unsigned i=2;i<I30_PLAYBACK_SLOTS-2U;++i)
        if ((out->slots[(out->cursor+i)%I30_PLAYBACK_SLOTS].dwFlags&mask)!=ready)
            return 0;
#endif
    const unsigned second=out->slots[(out->cursor+I30_PLAYBACK_SLOTS-2U)%I30_PLAYBACK_SLOTS].dwFlags&mask;
    return (out->slots[out->cursor].dwFlags&mask)==ready &&
           (out->slots[(out->cursor+1U)%I30_PLAYBACK_SLOTS].dwFlags&mask)==ready &&
           (second==ready || second==queued) &&
           (out->slots[(out->cursor+I30_PLAYBACK_SLOTS-1U)%I30_PLAYBACK_SLOTS].dwFlags&mask)==queued;
}
/* Two complete predecessors can cover two periods. Insist on both
 * queued predecessors and both free successors for this additional case. */
static int prime_prompt96(const Projection *v, const I30TrialChannels *c, uint64_t now)
{
    if (stage95(v,c,now)) return 1;
    if (!ahead96(v,c,now) || c->pending[1]!=PROMPT_DEPTH59) return 0;
    const I30Playback *out=v->audio_output;
    return (out->slots[(out->cursor+I30_PLAYBACK_SLOTS-2U)%I30_PLAYBACK_SLOTS].dwFlags&WHDR_INQUEUE)!=0;
}
#elif defined(OASIS_PRIME95)
#define prime_prompt96 stage95
#endif

static int prompt_only92(const Projection *v, const I30TrialChannels *c)
{
    return prompt_path92(v,c) && !v->busy_deadline;
}
#endif

static int start_shared_audio(Projection *video, unsigned stream, uint32_t session)
{
    if (!video->shared_audio) {
        video->shared_audio = LocalAlloc(0, sizeof(*video->shared_audio));
        if (!video->shared_audio)
            return 0;
        i30_trial_channels_init(video->shared_audio);
#ifdef OASIS_PC_IDLE191
        video->shared_audio->split_credit195 = video->external91;
#endif
#ifdef OASIS_DEV48
        video->shared_audio->receiving = video->wire->audio_slots;
#endif
        video->shared_audio->audio.queue.attenuate_media = 1;
        video->shared_audio_tick = GetTickCount();
    }
    if (i30_trial_channels_start(video->shared_audio, stream, session)) return 0;
#ifdef OASIS_RING95
    video->waiting_header95=NULL;
#endif
    video->revoked_inflight &= ~(1U << stream);
#ifdef OASIS_RESUME61
    /* Only a newly started music lease replenishes the renewal budget. */
    if (stream == I30_MIX_MEDIA) video->renewed_echo = 0;
#endif
    return 1;
}

#ifdef OASIS_MEDIA_REJOIN
/* The phone can pause without STOP. Keep only its original wire session
 * number. Never retain PCM or treat the restored window as a PLAY request.
 * This is a transport ordering check, not a clock shared with the phone. */
static int resume_owner(Projection *v)
{
    return v->usb_audio && v->audio_state == CONFIGURED &&
#ifdef OASIS_RESUME61
        !v->close_pending && !v->goodbye_sent && v->media_grant &&
        v->input_picture && v->resume_picture && v->requested_focus == PROJECTED &&
#endif
        (v->revoked_inflight & 1U) && v->audio_session == v->paused_session &&
        v->audio_focused && v->audio_output && v->window &&
        v->granted_focus == PROJECTED && v->state == STREAMING &&
        i30_projection_surface() == v->window;
}

#ifdef OASIS_FOCUS57
static int restore_media_focus57(Projection *v)
{
    if (!v->restore_focus || !v->resume_picture || !v->input_picture ||
        !v->window || v->granted_focus != PROJECTED || v->state != STREAMING ||
        i30_projection_surface() != v->window) return 1;
    v->restore_focus = 0;
    if (v->close_pending || v->goodbye_sent || v->audio_focused || v->audio_output ||
        v->resume_phase != RESUME_PAUSED || v->audio_state != CONFIGURED ||
        !(v->revoked_inflight & 1U) || v->audio_session != v->paused_session) return 1;
    v->audio_output = i30_playback_acquire();
#ifdef OASIS_ROUTE77
    wave_lease77(v);
#endif
    if (!v->audio_output) return 1;
    if (i30_projection_surface() != v->window) {
        release_audio_output(v);
        return 1;
    }
    /* Restore focus once, never synthesize a PLAY key. The phone owns its
     * pause decision. Keep the fresh PONG barrier before accepting any AU. */
    const uint8_t gain[] = {0,19,8,6,16,1};
    if (!v->wire->send(v->wire->context,0,0,gain,sizeof(gain))) {
        release_audio_output(v);
        return 0;
    }
    o50(19,4,6,1);
    v->media_grant = v->audio_focused = 1;
    v->lost_music_focus = 0;
    v->resume_phase = RESUME_GRANTED;
    return 1;
}
#endif

static int media_barrier(Projection *v)
{
    if (v->resume_phase != RESUME_GRANTED || !v->resume_picture || !resume_owner(v))
        return 1;
    if (v->resume_seq == 0x7fffffffU) {
        v->resume_phase = 0;
        return 1;
    }
    uint8_t ping[8] = {0, PING, 8};
    if (!v->resume_seq) v->resume_seq = GetTickCount() & 0x3fffffffU;
    uint8_t *end = put_varint(ping + 3, ++v->resume_seq);
    v->resume_tick = GetTickCount();
    v->resume_phase = RESUME_WAIT;
#ifdef OASIS_PEER70
    o50(98,4,v->resume_phase,0);
#endif
    return v->wire->send(v->wire->context, 0, 0, ping, (unsigned)(end - ping));
}

static void media_echo(Projection *v, const uint8_t *msg, unsigned len)
{
    if (v->resume_phase != RESUME_WAIT || !resume_owner(v) ||
        GetTickCount() - v->resume_tick > 3000U) return;
    uint8_t buf[8] = {0, 12, 8};
    unsigned n = (unsigned)(put_varint(buf + 3, v->resume_seq) - buf);
    if (len != n) return;
    for (unsigned i = 0; i < n; i++) if (msg[i] != buf[i]) return;
    v->resume_phase = RESUME_READY;
#ifdef OASIS_PEER70
    o50(99,4,v->resume_phase,0);
#endif
    OutputDebugStringW(L"OASIS38 media focus echo.\r\n");
}
#endif

/* Discard only correctly framed data from a revoked stream. No PCM copy,
 * playback, ACK or restart. STOP/CLOSE and the next START clear the bit. */
static int late_audio(Projection *video, unsigned mask, unsigned size)
{
    if (size <= 10U || size - 10U > I30_TRIAL_PACKET_MAX ||
        (size - 10U) % (mask == 1U ? 4U : 2U) || !yield_preempted_audio(video))
        return -1;
    if (!(video->revoked_inflight & mask)) return 0;
#ifdef OASIS_MEDIA_BURST
    /* No sequence ID on DATA. Keep the old music stream retired through
     * the entire in-flight burst, even if the display has returned. */
    if (mask == 1U) return video->audio_state == CONFIGURED ? 1 : -1;
#endif
    video->revoked_inflight &= ~mask;
    return 1;
}

static int receive_shared_audio(Projection *video, unsigned stream, uint32_t session,
                                const uint8_t *pcm, unsigned bytes)
{
    if (!video->audio_focused || !video->audio_output) return 0;
    if (i30_projection_surface() != video->window) {
#ifdef I30_SHARED_PREEMPT
#ifdef OASIS_ADMIT68
#if defined(I30_DEVICE_BUILD) || !defined(OASIS_PUBLISH66) || !defined(OASIS_WORK65)
#error Admission trace requires the PC AAC publication trial
#endif
        /* collect65 already logged a decoded result, but this slot never
         * entered the mixer. Capture the actual pre-retirement queue. */
        if (stream == I30_MIX_MEDIA && video->shared_audio && video->aac65 &&
            bytes == 4096 && pcm == (const uint8_t *)video->shared_audio->decoded[
                (video->shared_audio->media_head + video->shared_audio->pending[0]) % MUSIC_DEPTH])
            o50(96,4,video->shared_audio->media_head,video->shared_audio->pending[0]);
#endif
        /* Ownership changed after late_audio validated this DATA. Preserve
         * the same retired-stream semantics as loss before dispatch. */
        return retire_preempted_audio(video) &&
               late_audio(video, 1U << stream, bytes + 10U) == 1;
#else
        return 0;
#endif
    }
#ifdef OASIS_PROMPT92
    I30TrialChannels *c = video->shared_audio;
    int fresh = stream == I30_MIX_GUIDANCE && c && prompt_only92(video,c) &&
        !c->pending[1] && !c->audio.queue.used[1];
    if (i30_trial_channels_receive(c, stream, session, pcm, bytes)) return 0;
    /* Do not inherit time debt from a preceding, already empty prompt. */
    if (fresh) video->shared_audio_due = 0;
    return 1;
#else
    return i30_trial_channels_receive(video->shared_audio, stream, session, pcm, bytes) == 0;
#endif
}

static int send_shared_audio_credit(void *context, unsigned stream, uint32_t session)
{
    Projection *video = context;
    if (i30_projection_surface() != video->window)
#ifdef I30_SHARED_PREEMPT
        return I30_ACK_PREEMPTED;
#else
        return 0;
#endif
    const unsigned channel = stream == I30_MIX_MEDIA ? I30_PROJECTION_AUDIO_CHANNEL :
                                                        I30_PROJECTION_GUIDANCE_CHANNEL;
    uint8_t ack[10] = {0x80, 4, 8};
    uint8_t *end = put_varint(ack + 3, session);
    *end++ = 16;
    *end++ = 1;
    int sent = video->wire->send(video->wire->context, channel, 0, ack, (unsigned)(end - ack));
#ifdef OASIS_PUBLISH66
    if (stream==I30_MIX_MEDIA && sent==1)
        o50(87,4,video->shared_audio->media_head,video->shared_audio->pending[0]);
#endif
#ifdef I30_SHARED_PREEMPT
    return sent == 1;
#else
    return sent;
#endif
}

static unsigned write_shared_audio(void *context, const uint8_t *pcm, size_t bytes)
{
    Projection *video = context;
    if (i30_projection_surface() != video->window) {
#ifdef I30_SHARED_PREEMPT
        /* Let the mixer unwind its active ticket before revoking output. */
        video->output_preempted = 1;
#endif
        return 2;
    }
    MMRESULT result = submit_pcm(video, pcm, (DWORD)bytes);
    I30_FIELD_COUNT(video->diag, pcm_queued, result == MMSYSERR_NOERROR ? bytes : 0U);
    I30_FIELD_COUNT(video->diag, pcm_busy, result == WAVERR_STILLPLAYING);
    if (result != MMSYSERR_NOERROR && result != WAVERR_STILLPLAYING)
        FIELD_EVENT(video, "waveout_error", result, 0);
    return result == MMSYSERR_NOERROR ? 0U : result == WAVERR_STILLPLAYING ? 1U : 2U;
}

#ifdef OASIS_PROMPT_GAP
/* The .061 SAF mixer restarts its fade on a starved stream. Bridge only
 * gaps between real mixed blocks, never hold a prompt for its next packet.
 * No wire credit, audio deadline change, queued catch-up or repeated PCM. */
static int bridge_prompt_gap(Projection *v, uint64_t now)
{
    static const uint8_t silence[I30_PLAYBACK_BYTES] = {0};
    I30TrialChannels *c = v->shared_audio;
    if (now < v->gap_next || now >= v->gap_end || v->busy_deadline ||
        v->audio_state != STREAMING || v->guidance_state != STREAMING ||
        c->pending[0] || c->pending[1] || c->audio.queue.used[0] || c->audio.queue.used[1])
        return 1;
    for (unsigned i = 0; i < I30_SLOT_COUNT(v->audio_output); ++i)
        if (v->audio_output->slots[i].dwFlags & WHDR_INQUEUE)
            return 1;
    v->gap_next = now + SHARED_AUDIO_PERIOD_MS;
#ifdef I30_GAP_LEASE
    v->gap_lease = GAP_SUBMITTING;
#endif
    MMRESULT rc = submit_pcm(v, silence, sizeof(silence));
#ifdef I30_GAP_LEASE
    const int revoked = v->gap_lease == GAP_REVOKED;
    v->gap_lease = GAP_IDLE;
    if (revoked) {
        v->gap_end = 0;
        return retire_preempted_audio(v);
    }
#endif
    if (rc == MMSYSERR_NOERROR || rc == WAVERR_STILLPLAYING) return 1;
    v->gap_end = 0;
    return lose_audio_focus(v);
}
#endif

#ifdef OASIS_MUSIC_HEAD
/* PC comparison only. Consume the first music block through a normal ticket,
 * retaining the entire first prompt. Never wait for the next music block. */
static int submit_music_head(Projection *v, I30TrialChannels *c)
{
    I30GuidanceTrial *a = &c->audio;
    I30PcmQueue *q = &a->queue;
    if (c->ack_failed || a->output_in_progress || a->output_blocked || q->active ||
        q->generation == UINT64_MAX || q->used[0] != I30_MIX_BLOCK_BYTES ||
        q->used[1] != I30_MIX_BLOCK_BYTES) return -1;
    const uint64_t ticket = ++q->generation;
    q->selected = q->active = 1U;
    a->output_in_progress = 1;
    unsigned result = write_shared_audio(v, q->pcm[I30_MIX_MEDIA], I30_MIX_BLOCK_BYTES);
    a->output_in_progress = 0;
    if (i30_pcm_finish(q, ticket, result == 0U)) return -1;
    return result == 0U ? 1 : result == 1U ? 0 : -1;
}
#endif

#ifdef OASIS_PC_IDLE191
/* The split route never receives a matching USB music block. A full
 * guide block on a freshly acquired output need not wait a pairing period.
 * Subsequent packets, short tails and busy retries keep their deadlines. */
static int first_guide191(const Projection *v, const I30TrialChannels *c)
{
    const I30Playback *out = v->audio_output;
    if (!v->external91 || !v->window || !v->audio_focused || v->goodbye_sent ||
        v->output_preempted || v->busy_deadline || v->close_pending ||
        !out || !out->handle || out->closing || out->reset_done || out->submitted_mask ||
        out->cursor || out->prepared != (1U << I30_SLOT_COUNT(out))-1U ||
        c->ack_failed || c->audio.output_in_progress || c->audio.output_blocked ||
        c->audio.queue.active || c->pending[0] || c->audio.queue.used[0] ||
        !c->audio.streaming[1] || c->audio.session[1] != v->guidance_session ||
        c->audio.queue.used[1] != I30_MIX_BLOCK_BYTES || v->guidance_state != STREAMING)
        return 0;
    for (unsigned i = 0; i < I30_SLOT_COUNT(out); ++i) {
        const volatile WAVEHDR *slot = &out->slots[i];
        if ((slot->dwFlags & (WHDR_PREPARED | WHDR_INQUEUE)) != WHDR_PREPARED) return 0;
    }
    return i30_projection_surface() == v->window;
}
#endif

#ifdef OASIS_PC_PACKET196
static int write_fragment196(Projection *v, I30TrialChannels *c)
{
    uint64_t ticket;
    const uint8_t *payload;
    size_t bytes;
    I30PcmQueue *q=&c->audio.queue;
    if (!v->external91 || v->guidance_state!=STREAMING || v->audio_state==STREAMING ||
        !v->audio_focused || v->close_pending || v->goodbye_sent ||
        v->guidance_session!=c->audio.session[1] || !fragment196(c) ||
        i30_pcm_borrow_guide(q,&ticket,&payload,&bytes)!=1)
        return -1;
    c->audio.output_in_progress=1;
    unsigned rc=write_shared_audio(v,payload,bytes);
    c->audio.output_in_progress=0;
    if (i30_pcm_finish(q,ticket,rc==0U)) return -1;
    return !rc ? 1 : rc==1U ? 0 : -1;
}
#endif

static int pump_shared_audio(Projection *video)
{
    I30TrialChannels *channels = video->shared_audio;
    if (!channels || !video->audio_focused || !video->audio_output)
        return 1;
    uint32_t tick = GetTickCount();
    video->shared_audio_time += (uint32_t)(tick - video->shared_audio_tick);
    video->shared_audio_tick = tick;
    const uint64_t now = video->shared_audio_time;
#ifdef OASIS_RECLAIM59
    int late_slot = 0;
#endif
    if (video->busy_deadline && now >= video->busy_deadline) {
#ifdef OASIS_STALL58
        unsigned in_queue = 0;
        for (unsigned i=0; i<I30_PLAYBACK_SLOTS; ++i)
            if (video->audio_output->slots[i].dwFlags & WHDR_INQUEUE) in_queue |= 1U << i;
        o50(21,4,in_queue,(uint32_t)(now-video->busy_deadline));
#endif
#ifdef OASIS_RECLAIM59
        /* A late poll does not imply a stuck driver. Only a completed
         * current header can go through the normal ownership checks once.
         * No waiting, timer renewal, credit changes or cursor advance here. */
        I30Playback *out=video->audio_output;
        if (out->cursor>=I30_PLAYBACK_SLOTS || out->closing ||
            (out->slots[out->cursor].dwFlags & (WHDR_DONE|WHDR_INQUEUE))!=WHDR_DONE)
            return lose_audio_focus(video);
        late_slot=1;
#else
        return lose_audio_focus(video);
#endif
    }
#ifdef OASIS_MEDIA_BURST
    unsigned budget = 4U;
#ifdef OASIS_RECLAIM59
    if (late_slot) budget = 1U;
#endif
#ifdef OASIS_PC_IDLE191
    /* The external music route has no second USB stream to pair. Carry
     * only elapsed periods of a live prompt, never a driver retry. */
    const int prompt92 = video->external91 && !video->busy_deadline &&
        !video->goodbye_sent && !video->close_pending && !video->output_preempted &&
        video->guidance_state==STREAMING && video->audio_state!=STREAMING &&
        channels->audio.streaming[1] && channels->audio.session[1]==video->guidance_session &&
        !channels->pending[0] && !channels->audio.queue.used[0];
    if (prompt92) budget = 2U;
#elif defined(OASIS_PROMPT92)
    /* A driver retry gets exactly its existing attempt. Limit prompt-only
     * work to two elapsed periods per poll, including a partial head. */
#ifdef OASIS_RING95
    int prompt92 = prompt_only92(video,channels);
    if (video->busy_deadline && !late_slot && video->waiting_header95) {
        const WAVEHDR *head=prompt_header95(video,channels);
        if (same_header95(video,head) &&
            (head->dwFlags & (WHDR_PREPARED|WHDR_DONE|WHDR_INQUEUE))==(WHDR_PREPARED|WHDR_DONE))
            prompt92=1;
    }
#else
    const int prompt92 = prompt_only92(video,channels);
#endif
    if (prompt92) budget = 2U;
#endif
next_block:
    if (!yield_preempted_audio(video)) return 0;
    if (!video->audio_focused || !video->audio_output) return 1;
#endif
#ifdef OASIS_JOIN_20
    /* Bridge inter-channel skew only on the first block of a fresh packet.
     * A multi-block packet after an idle gap can also see a past-due clock.
     * Never start a new deadline on a partial pump or a driver retry. */
    const unsigned packet_bytes = channels->length[I30_MIX_MEDIA];
    const int pairable = channels->pending[I30_MIX_MEDIA] &&
                          !channels->offset[I30_MIX_MEDIA] &&
                          !channels->audio.queue.used[I30_MIX_MEDIA] &&
                          (packet_bytes == I30_MIX_BLOCK_BYTES
#ifdef OASIS_PAIR_MULTIBLOCK
                           || packet_bytes == 2U * I30_MIX_BLOCK_BYTES
                           || packet_bytes == 4U * I30_MIX_BLOCK_BYTES
#endif
                          );
#endif
#ifdef OASIS_MIX_WINDOW_TRIAL
    const int new_media = channels->pending[I30_MIX_MEDIA] &&
                          !channels->audio.queue.used[I30_MIX_MEDIA];
#endif
    for (unsigned stream = 0; stream < 2U; ++stream) {
        if (!channels->pending[stream]) continue;
        int queued = i30_trial_channels_pump(channels, stream, send_shared_audio_credit, video);
#ifdef I30_SHARED_PREEMPT
        if (queued == I30_ACK_PREEMPTED) return retire_preempted_audio(video);
#endif
        if (queued < 0) return 0;
#ifdef OASIS_MEDIA_BURST
        /* 8192-byte music payloads straddle 3840-byte output blocks. Allow
         * one successor to finish a partial block, never ACK it early. */
        if (queued && (stream == I30_MIX_MEDIA
#ifdef OASIS_PROMPT92
                       || (prompt92 && stream == I30_MIX_GUIDANCE)
#endif
                       ) && channels->pending[stream] &&
            channels->audio.queue.used[stream] < I30_MIX_BLOCK_BYTES) {
            queued = i30_trial_channels_pump(channels, stream, send_shared_audio_credit, video);
#ifdef I30_SHARED_PREEMPT
            if (queued == I30_ACK_PREEMPTED) return retire_preempted_audio(video);
#endif
            if (queued < 0) return 0;
        }
#endif
    }

    const size_t guide = channels->audio.queue.used[I30_MIX_GUIDANCE];
    const int full = channels->audio.queue.used[I30_MIX_MEDIA] == I30_MIX_BLOCK_BYTES ||
#ifdef OASIS_PC_PACKET196
                     fragment196(channels) ||
#endif
                     guide == I30_MIX_BLOCK_BYTES;
    if (guide && guide < I30_MIX_BLOCK_BYTES && !channels->pending[I30_MIX_GUIDANCE] &&
        !channels->tail_armed) {
        uint64_t tail_due = now + SHARED_AUDIO_PERIOD_MS;
#ifdef OASIS_PC_IDLE191
        /* A credited continuation can be behind a video fragment. Allow
         * the buffered PCM duration in addition to one output period.
         * Never extend an armed deadline or drain after STOP. */
        if (prompt92)
            tail_due += (guide * SHARED_AUDIO_PERIOD_MS + I30_MIX_BLOCK_BYTES - 1U) /
                        I30_MIX_BLOCK_BYTES;
#endif
        if (i30_trial_channels_arm_tail(channels, video->guidance_session, tail_due)) return 0;
    }
    if (!full && !channels->tail_armed) {
#ifdef OASIS_PROMPT_GAP
        return bridge_prompt_gap(video, now);
#else
        return 1;
#endif
    }
#ifdef OASIS_MIX_WINDOW_TRIAL
    /* A deadline left behind by an empty queue can already be expired
     * when music arrives. During an active prompt, let the receiver read
     * its next packet before sending music alone. Arm once per fresh block.
     * Never delay a queued prompt, a busy retry or a preemption. */
    if (!video->shared_audio_due ||
        (new_media && !guide && !video->busy_deadline && now >= video->shared_audio_due &&
         video->guidance_state == STREAMING))
#else
    if (!video->shared_audio_due)
#endif
#ifdef OASIS_PC_IDLE191
        video->shared_audio_due = first_guide191(video,channels) ? now : now + SHARED_AUDIO_PERIOD_MS;
#elif defined(OASIS_START96)
        video->shared_audio_due = prompt92 && start_prompt96(video,channels) ?
                                  now : now + SHARED_AUDIO_PERIOD_MS;
#else
        video->shared_audio_due = now + SHARED_AUDIO_PERIOD_MS;
#endif
#ifdef OASIS_JOIN_20
    if (guide) video->missed_prompt = 0;
    if (guide || video->guidance_state != STREAMING || video->busy_deadline)
        video->pair_until = 0;
    else if (pairable && !video->missed_prompt && !video->pair_until)
        video->pair_until = now + 3U * SHARED_AUDIO_PERIOD_MS;
    if (video->pair_until && now < video->pair_until)
        return 1;
    /* A silent prompt channel must not throttle every music block. */
    if (video->pair_until) video->missed_prompt = 1;
    video->pair_until = 0;
#endif
#ifdef OASIS_A009
    /* Start on the first complete pair. An already queued second pair
     * can occupy a different WaveOut slot without waiting for a timer.
     * Never wait here for another packet or overtake a busy retry. */
    const int first_pair = !video->mixed_started && guide == I30_MIX_BLOCK_BYTES &&
                           channels->audio.queue.used[I30_MIX_MEDIA] == I30_MIX_BLOCK_BYTES;
    if (first_pair && !video->busy_deadline)
        video->shared_audio_due = now;
#endif
#ifdef OASIS_RETURNED96
    /* An observed hardware completion is distinct from an ordinary timer
     * retry. Consume its one-shot token even if this attempt is refused.
     * Do not advance the mixer, the clock or the original busy deadline. */
    const WAVEHDR *returned=video->returned96;
    video->returned96=NULL;
    const int notified96=returned && !late_slot && video->busy_deadline>now &&
        video->shared_audio_due==now+1U && returned==prompt_header95(video,channels) &&
        (returned->dwFlags&(WHDR_DONE|WHDR_PREPARED|WHDR_INQUEUE))==(WHDR_DONE|WHDR_PREPARED) &&
        i30_projection_surface()==video->window;
#endif
#ifdef OASIS_SCAN127
#if defined(I30_DEVICE_BUILD) || !defined(OASIS_CLOSED117) || !defined(OASIS_DEEP121) || !defined(OASIS_PRIME125)
#error Only a closed deep guidance run may observe serial occupancy
#endif
    if (channels->pending[1] && channels->length[1]==640U) {
        unsigned occupied=0;
        for (unsigned i=0;i<I30_PLAYBACK_SLOTS;++i)
            if (video->audio_output->slots[i].dwFlags&WHDR_INQUEUE) ++occupied;
        o50(127,6,occupied,now<video->shared_audio_due ? (unsigned)(video->shared_audio_due-now) : 0);
    }
#endif
    if (now < video->shared_audio_due
#ifdef OASIS_PRIME125
        && !(prompt92 && prime125(video,channels,now))
#endif
#ifdef OASIS_RETURNED96
        && !notified96
#endif
#ifdef OASIS_AHEAD96
        && !(prompt92 && ahead96(video,channels,now) &&
             (video->priming95 ? prime_prompt96(video,channels,now) :
              video->shared_audio_due-now<=SHARED_AUDIO_PERIOD_MS))
#endif
#ifdef OASIS_STAGE95
        && !(prompt92 &&
#ifdef OASIS_PRIME95
             video->priming95 &&
#endif
             stage95(video,channels,now))
#endif
       ) return 1;
    const int tail = channels->tail_armed && now >= channels->tail_deadline && guide &&
                     guide < I30_MIX_BLOCK_BYTES && !channels->pending[I30_MIX_GUIDANCE];
    if (!full && !tail)
        return 1;
#ifdef OASIS_RING95
    if (!late_slot && !tail && now>=video->shared_audio_due) {
        const WAVEHDR *head=prompt_header95(video,channels);
        if (head && (!video->busy_deadline || same_header95(video,head)) &&
            (head->dwFlags & (WHDR_PREPARED|WHDR_DONE|WHDR_INQUEUE))==(WHDR_PREPARED|WHDR_INQUEUE) &&
            i30_projection_surface()==video->window) {
            if (!video->busy_deadline) video->busy_deadline=now+250U;
            video->waited_header95=1;
            video->waiting_header95=head;
            video->waiting_session95=video->guidance_session;
            video->waiting_window95=video->window;
            return 1;
        }
    }
#ifdef OASIS_AHEAD96
    /* A rejected write has exactly one retry in this poll. Only confirmed
     * acceptance can restore ordinary, due prompt work. */
    const int retry96=!late_slot && !prompt92 && video->busy_deadline && !video->waiting_header95 &&
        channels->pending[1]==PROMPT_DEPTH59 && prompt_header95(video,channels) &&
        (video->audio_output->slots[video->audio_output->cursor].dwFlags&
         (WHDR_DONE|WHDR_INQUEUE))==WHDR_DONE;
#endif
    /* Actual WaveOut refusals always keep the original retry policy. */
    video->waiting_header95=NULL;
#endif
    int rendered;
#ifdef I30_SHARED_PREEMPT
    video->output_preempted = 0;
#endif
#ifdef OASIS_MUSIC_HEAD
    if (first_pair && channels->pending[0] && channels->pending[1] &&
        channels->length[0] - channels->offset[0] >= I30_MIX_BLOCK_BYTES &&
        channels->length[1] - channels->offset[1] >= 640U)
        rendered = submit_music_head(video, channels);
    else
#endif
#ifdef OASIS_DRAIN96
    if (!late_slot && !tail && now>=video->shared_audio_due && draining_busy96(video,channels))
        rendered = 0;
    else
#endif
#ifdef OASIS_PC_PACKET196
        if (fragment196(channels))
            rendered = write_fragment196(video,channels);
        else
#endif
        rendered = tail ? i30_trial_channels_render_tail(channels, now, write_shared_audio, video) :
                          i30_trial_channels_render(channels, write_shared_audio, video);
#ifdef I30_SHARED_PREEMPT
    if (video->output_preempted) return retire_preempted_audio(video);
#endif
#ifdef OASIS_RECLAIM59
    if (late_slot) {
#ifdef OASIS_STALL58
        o50(23,4,rendered>0,0);
#endif
        if (!rendered) return lose_audio_focus(video);
        late_slot=0;
    }
#endif
#if defined(OASIS_COMMIT123) || defined(OASIS_PC_IDLE191)
#if defined(OASIS_COMMIT123) && !defined(OASIS_CLOSED117) && !defined(OASIS_CHECK_PROMPT92)
#error Only closed guidance or the ARM ownership fixture
#endif
    if (rendered>0 &&
#ifdef OASIS_PC_PACKET196
        guide &&
#else
        guide==I30_MIX_BLOCK_BYTES &&
#endif
        channels->pending[1] &&
#ifdef OASIS_PC_IDLE191
        channels->split_credit195 && channels->offset[1]==channels->length[1] &&
        !channels->audio.resampler.phase) {
#elif defined(OASIS_BOUNDARY151)
        at_boundary151(channels)) {
#else
        channels->length[1]==640U && channels->offset[1]==640U && !channels->audio.resampler.phase) {
#endif
        if (channels->audio.queue.used[1] || channels->ack_failed || !video->external91 ||
            channels->audio.output_in_progress || !channels->audio.streaming[1] ||
            channels->audio.session[1]!=video->guidance_session || !video->audio_focused ||
            video->guidance_state!=STREAMING || video->goodbye_sent) return 0;
        int finished=complete123(channels,I30_MIX_GUIDANCE,send_shared_audio_credit,video);
        if (finished==I30_ACK_PREEMPTED) return retire_preempted_audio(video);
        if (finished!=1) return 0;
    }
#endif
    if (rendered < 0) {
#ifdef OASIS_STALL58
        o50(22,4,channels->pending[0],channels->pending[1]);
#endif
        return lose_audio_focus(video);
    }
#ifdef OASIS_PROMPT_GAP
    if (rendered) {
        video->gap_next = now + SHARED_AUDIO_PERIOD_MS;
#ifdef OASIS_DEV48
        /* At exactly the next PCM boundary, a video-fragment poll may run
         * before the following music and guidance packets are dispatched.
         * A gap exists only after that boundary. Never postpone real PCM,
         * and retain the normal cadence between subsequent silent blocks. */
        ++video->gap_next;
#endif
        video->gap_end = guide && video->audio_state == STREAMING &&
                         video->guidance_state == STREAMING ? now + 400U : 0;
    }
#endif
    if (rendered)
        video->busy_deadline = 0;
    else if (!video->busy_deadline)
        video->busy_deadline = now + 250U;
#ifdef OASIS_MEDIA_BURST
#ifdef OASIS_A009
    if (rendered && first_pair) {
        video->mixed_started = 1;
        if (budget > 1 && channels->pending[0] && channels->pending[1] &&
            channels->length[0] - channels->offset[0] >= I30_MIX_BLOCK_BYTES &&
            channels->length[1] - channels->offset[1] >= 640U) {
            budget = 1;
            video->shared_audio_due = now;
            goto next_block;
        }
    }
#endif
#if defined(OASIS_PROMPT92) || defined(OASIS_PC_IDLE191)
#ifdef OASIS_READY95
    /* The USB guidance queue can reach its limit in the same service call
     * that frees a mixer block. Fill that block immediately, without a
     * second WaveOut call or waiting for a future poll merely to copy PCM.
     * Only the original pump may emit an ACK, after a complete transfer. */
    if (rendered && guide == I30_MIX_BLOCK_BYTES &&
        (channels->pending[1]==PROMPT_DEPTH59
#ifdef OASIS_REFILL120
#if defined(I30_DEVICE_BUILD) || !defined(OASIS_PC_SW88) || !defined(OASIS_PROMPT59)
#error Short guidance refill is for the isolated PC ARM receiver only
#endif
#ifdef OASIS_SLICE154
         || (prompt92 && slice154(video,channels))
#endif
         /* One whole 20 ms mono message behind the just accepted block.
          * No partial tail, second output call or speculative credit. */
         || (prompt92 && channels->pending[1]==1U && !channels->offset[1] &&
             channels->length[1]==640U && !channels->audio.resampler.phase &&
             channels->audio.session[1]==video->guidance_session &&
             video->window && i30_projection_surface()==video->window)
#endif
        ) && prompt_path92(video,channels) && !channels->audio.queue.used[1]) {
        if (!yield_preempted_audio(video)) return 0;
        if (!video->audio_focused || !video->audio_output) return 1;
        int filled = i30_trial_channels_pump(channels, I30_MIX_GUIDANCE,
                                             send_shared_audio_credit, video);
        if (filled == I30_ACK_PREEMPTED) return retire_preempted_audio(video);
        if (filled < 0) return 0;
    }
#endif
#ifdef OASIS_AHEAD96
    if (retry96 && rendered && prompt_only92(video,channels) &&
        video->window==i30_projection_surface() && !video->output_preempted) {
        prompt92=1;
        budget=2U;
    }
#endif
    if (prompt92 && rendered && guide == I30_MIX_BLOCK_BYTES && channels->pending[1]) {
        /* Keep sub-period lateness instead of adding the entire wake-up
         * delay after each successful block. Never wait on WaveOut here. */
        uint64_t next = video->shared_audio_due + SHARED_AUDIO_PERIOD_MS;
        if (next > now) {
            video->shared_audio_due = next;
            return 1;
        }
        if (budget > 1U) {
            budget = 1U;
            video->shared_audio_due = next;
            goto next_block;
        }
#if defined(OASIS_CARRY93) || defined(OASIS_PC_IDLE191)
        /* This poll has already handed off two real blocks. A third one
         * may also be due. Carry at most one overdue period into a later
         * poll, only while the same guidance queue still owns work. */
        video->shared_audio_due = now-next > SHARED_AUDIO_PERIOD_MS ?
                                  now-SHARED_AUDIO_PERIOD_MS : next;
        return 1;
#endif
    }
#endif
    /* A delayed receive can exceed several periods. Retain the cadence
     * only while music is backlogged. Limit work to one WaveOut ring and
     * never wait for a slot, bypass a prompt, or reuse an accepted block. */
    /* Some phones leave navigation STARTed between prompts. A silent
     * channel must not prevent an overdue 8 KiB burst from reaching its
     * first credit. Require actual backlog, not just an open stream.
     * Stop at the first queued prompt, including an incomplete tail. */
    const int silent_burst = channels->pending[I30_MIX_MEDIA] >= 2U &&
        channels->length[I30_MIX_MEDIA] == 8192U &&
        !channels->pending[I30_MIX_GUIDANCE] && !channels->tail_armed;
    if (rendered && --budget && channels->pending[I30_MIX_MEDIA] &&
        !guide && (video->guidance_state != STREAMING || silent_burst) &&
        now - video->shared_audio_due >= SHARED_AUDIO_PERIOD_MS) {
        video->shared_audio_due += SHARED_AUDIO_PERIOD_MS;
        goto next_block;
    }
#endif
#ifdef OASIS_CADENCE51
    /* LC produces 1024 samples, the device consumes 960. Retain fractional
     * lateness between polls. Never carry a debt across idle or driver retry,
     * and leave actual guidance and mixed first-pair timing unchanged. */
    if (rendered && !guide && !channels->pending[1] && !channels->tail_armed &&
        channels->pending[0] && channels->length[0] == 4096U &&
        now - video->shared_audio_due < SHARED_AUDIO_PERIOD_MS) {
        video->shared_audio_due += SHARED_AUDIO_PERIOD_MS;
        return 1;
    }
#endif
#ifdef OASIS_PC_PACKET196
    if (rendered && video->external91 && guide && guide<I30_MIX_BLOCK_BYTES && !tail) {
#ifdef OASIS_PC_CADENCE206
#if !defined(OASIS_PC_RESERVE205) || !defined(OASIS_MEDIA_BURST)
#error Fragment cadence requires the isolated route reserve worker
#endif
        /* Avoid compounding poll lateness at every packet boundary.
         * Only carry a live prompt's last scheduled time. A driver retry,
         * a stale deadline or a fresh output always starts at this poll.
         * No second submit or early credit on this path. */
        const uint64_t due = video->shared_audio_due;
        if (prompt92 && due && now>=due && now-due<=SHARED_AUDIO_PERIOD_MS &&
            video->audio_output && video->audio_output->submitted_mask &&
            video->audio_output->submitted_mask!=1U && !channels->pending[1] &&
            !channels->ack_failed && channels->split_credit195) {
            video->shared_audio_due = due + guide/192U;
            return 1;
        }
#endif
        video->shared_audio_due = now + guide/192U;
        return 1;
    }
#endif
    /* Retry a busy driver without consuming queued data or spinning at one tick. */
    video->shared_audio_due = now + (rendered ? SHARED_AUDIO_PERIOD_MS : 1U);
    return 1;
}
#endif

#if O50_MEDIA_CODEC == 2 || O50_MEDIA_CODEC == 4
#include "experiments/ce_aac50.h"
#endif

#ifdef OASIS_WORK65
#include "experiments/decode65.h"
#endif
#ifdef OASIS_WORK65
/* Pump only after the reserved PCM slot is published. The next TLS message
 * may already be assembled, but cannot change focus/session or issue ACKs. */
static int collect65(Projection *v, unsigned timeout)
{
    Decode65 *job = v->aac65;
    if (!job || !job->pending) return 1;
#ifdef OASIS_INLINE90
    (void)timeout; /* queue65 has returned with an owner-local result. */
#else
    unsigned state = WaitForSingleObject(job->done, timeout);
#ifdef OASIS_PUMP65
    if (state == 258U && !timeout) {
        o50(82,4,job->slot,0);
        return GetTickCount()-job->start < 250U;
    }
#endif
    if (state) return 0;
#endif
    job->pending = 0;
    I30TrialChannels *c = v->shared_audio;
    o50(11,4,job->result,GetTickCount()-job->start);
    if (job->result != 4096 || !c || !v->lc.active || v->audio_state != STREAMING ||
        v->audio_session != job->session || c->pending[0] >= MUSIC_DEPTH ||
        (c->media_head+c->pending[0])%MUSIC_DEPTH != job->slot ||
        job->output != c->decoded[job->slot]) return 0;
    o50(8,0,1,job->bytes);
    o50(12,4,0,v->lc.used());
    return receive_shared_audio(v,I30_MIX_MEDIA,job->session,
                                (const uint8_t *)job->output,4096);
}
#endif

static int audio_message(Projection *video, unsigned flags, unsigned code,
                         const uint8_t *message, unsigned length)
{
    const I30SecureChannel *wire = video->wire;
    const unsigned channel = I30_PROJECTION_AUDIO_CHANNEL;
    uint32_t one = 0, two = 0;
#ifdef I30_SHARED_AUDIO
#ifdef OASIS_MEDIA_REJOIN
    if ((flags == CONTROL && code == CLOSE) ||
        (!flags && (code == STOP || code == SETUP || code == START))) {
        video->resume_phase = RESUME_OFF;
#ifdef OASIS_FOCUS57
        video->restore_focus = 0;
        if (code == CLOSE || code == SETUP) video->valid_lc_asc = 0;
#endif
    }
#endif
    if ((flags == CONTROL && code == CLOSE) || (!flags && code == STOP))
        video->revoked_inflight &= ~1U;
#endif
    if (flags == CONTROL) {
        if (code == CLOSE) {
#ifdef I30_SHARED_AUDIO
            if (video->usb_audio)
                stop_shared_audio(video, 1U);
            else
#endif
                release_audio(video);
            video->audio_state = ADVERTISED;
            return 1;
        }
        if (code != OPEN || video->audio_state != ADVERTISED ||
            fields(message + 2, length - 2, &one, &two) != 3 || two != channel)
            return 0;
        const uint8_t accepted[] = {0, 8, 8, 0};
        video->audio_state = OPENED;
        OutputDebugStringW(L"i30 CE PCM playback channel opened.\r\n");
        return wire->send(wire->context, channel, CONTROL, accepted, sizeof(accepted));
    }
    if (flags || video->audio_state == ADVERTISED)
        return 0;
#if O50_MEDIA_CODEC == 2 || O50_MEDIA_CODEC == 4
#ifdef OASIS_LC50
    if (code == CODEC || code == DATA) {
        if (!yield_preempted_audio(video)) return 0;
#ifdef OASIS_LC_REJOIN50
        /* Same live START, fresh focus and picture, matching bounded echo.
         * Never resume using retained PCM or transform history. Only LC
         * 48 kHz stereo is admitted, including in the reconnecting ADTS. */
#ifdef OASIS_RESUME61
        /* A late echo, or silence after a timely echo, strands the same
         * still-open START. Only valid renewed traffic can request one new
         * ordering check. Never decode/credit this triggering packet, accept
         * the stale echo, synthesize PLAY or relax the 3 s freshness check. */
        if (code == DATA && !video->renewed_echo &&
            (video->resume_phase == RESUME_WAIT || video->resume_phase == RESUME_READY) &&
            GetTickCount() - video->resume_tick > 3000U && resume_owner(video) &&
            video->lc.lib && video->shared_audio && video->shared_audio->receiving &&
            video->shared_audio->receiving[0] == message &&
            length > 10U && length <= I30_TRIAL_PACKET_MAX &&
            !((uintptr_t)(message+10) & 1U) && o50_adts(message+10,length-10) == 1) {
#ifdef OASIS_LC78
            I30TrialChannels *q=video->shared_audio;
            if (!q || !q->receiving || !owned78(q->receiving[0],message,length))return 0;
#endif
            video->renewed_echo = 1;
            video->resume_phase = RESUME_GRANTED;
            return media_barrier(video);
        }
#endif
        if (code == DATA && video->resume_phase == RESUME_READY &&
            GetTickCount() - video->resume_tick <= 3000U && resume_owner(video) &&
            video->lc.lib && length > 10 && length <= I30_TRIAL_PACKET_MAX &&
            o50_adts(message+10,length-10) == 1) {
#ifdef OASIS_LC78
            I30TrialChannels *q=video->shared_audio;
            if (!q || !q->receiving || !owned78(q->receiving[0],message,length))return 0;
#endif
            static const uint8_t asc[] = {0x11,0x90};
#ifdef OASIS_OPEN87
#if defined(I30_DEVICE_BUILD) || !defined(OASIS_LATE71) || !defined(OASIS_RESUME61)
#error PC late71 owner required
#endif
            /* Opening the local decoder can outlive either the foreground
             * lease or the echo. Keep READY identifiable until rechecked:
             * retire_preempted_audio needs it to recognize a paused START. */
            if (!lc50_start(&video->lc,asc)) {
                video->resume_phase=RESUME_OFF;
                return 0;
            }
            const int retained87=resume_owner(video);
            if (!retained87 || GetTickCount()-video->resume_tick>3000U) {
                lc50_stop(&video->lc);
                if (!retained87 || !resume_owner(video)) {
                    if (video->audio_focused && i30_projection_surface()!=video->window)
                        return retire_preempted_audio(video);
                    video->resume_phase=RESUME_OFF;
                    return 1;
                }
                /* No PCM or ACK for this AU. Spend only the original single
                 * renewal, never reuse the expired PONG or reopen in a loop. */
                if (!video->renewed_echo && video->shared_audio && video->shared_audio->receiving &&
                    video->shared_audio->receiving[0]==message && !((uintptr_t)(message+10)&1U)) {
                    video->renewed_echo=1;
                    video->resume_phase=RESUME_GRANTED;
                    return media_barrier(video);
                }
                video->resume_phase=RESUME_OFF;
                return 1;
            }
            video->resume_phase=RESUME_OFF;
#else
            video->resume_phase = RESUME_OFF;
            if (!lc50_start(&video->lc,asc)) return 0;
            if (!resume_owner(video) || GetTickCount() - video->resume_tick > 3000U) {
                lc50_stop(&video->lc);
                return yield_preempted_audio(video);
            }
#endif
            if (!start_shared_audio(video,I30_MIX_MEDIA,video->audio_session))
                return lose_audio_focus(video);
            video->audio_state = STREAMING;
            o50(13,4,1,0);
        }
#endif
#ifdef OASIS_RETIRE56
        /* A new START supersedes the revoked stream but grants no focus.
         * Leave START-before-grant intact. If the *payload* beats the grant,
         * validate it and retire only this new music lease as on focus loss.
         * No playback, new ACK or reuse of the previous echo. */
        if (!(video->revoked_inflight & 1U) && video->lost_music_focus &&
            !video->audio_focused && video->usb_audio && video->audio_state == STREAMING) {
            if (code == CODEC ? (length != 4 || !o50_asc(message+2,2)) :
                (length <= 10 || length > I30_TRIAL_PACKET_MAX ||
                 o50_adts(message+10,length-10) != 1)) return 0;
            stop_shared_audio(video, 1U);
            video->revoked_inflight |= 1U;
            video->paused_session = video->audio_session;
#ifdef OASIS_LATE71
#if !defined(OASIS_PEER70) || defined(I30_DEVICE_BUILD)
#error late71 requires the strict PC resume owner
#endif
            /* Retiring a premature AAC AU does not invalidate an already
             * presented foreground frame. Never create a new picture lease.
             * Gain and a new matching echo are still mandatory. */
            video->resume_picture = video->resume_picture && video->input_picture &&
                video->rendered && !video->await_restart_picture && !video->goodbye_sent &&
                video->state==STREAMING && video->requested_focus==PROJECTED &&
                video->granted_focus==PROJECTED && video->window &&
                i30_projection_surface()==video->window;
#else
            video->resume_picture = 0;
#endif
            video->resume_phase = video->close_pending ? RESUME_OFF : RESUME_PAUSED;
            o50(18,4,code,0);
            return 1;
        }
#endif
        if (video->revoked_inflight & 1u) return 1;
        if (video->audio_state != STREAMING || !video->audio_focused ||
            i30_projection_surface() != video->window) return 0;
        if (code == CODEC) {
            if (length != 4 || !o50_asc(message+2,2) || !lc50_start(&video->lc,message+2))
                return 0;
#ifdef OASIS_FOCUS57
            video->valid_lc_asc = 1;
#endif
            return audio_credit(video);
        }
        I30TrialChannels *c = video->shared_audio;
#ifdef OASIS_LC78
        if (!c || !c->receiving || !owned78(c->receiving[0],message,length))return 0;
#else
        if (!c || !c->receiving || c->receiving[0] != message ||
            length <= 10 || length > I30_TRIAL_PACKET_MAX ||
            ((uintptr_t)(message+10) & 1) || o50_adts(message+10,length-10) != 1)
            return 0;
#endif
#ifdef OASIS_FOCUS57
        /* Samsung may issue STOP / new START / ADTS without re-sending
         * AudioSpecificConfig. Keep only the fact that this SETUP saw
         * 11 90, never a decoder, credit or PCM from the previous START. */
        if (!video->lc.active && video->valid_lc_asc && video->audio_output &&
            video->media_grant && !video->close_pending && !video->goodbye_sent) {
            static const uint8_t asc[] = {0x11,0x90};
            if (!lc50_start(&video->lc,asc)) return 0;
            if (!still_owns_playback(video)) return yield_preempted_audio(video);
            o50(20,4,1,0);
        }
#endif
        if (!video->lc.active) return 0;
#ifdef OASIS_CADENCE51
        /* A long decode or delayed USB poll can leave all four slots full.
         * Try the normal nonblocking pump once before decoding another AU.
         * Never overwrite, grant early credit, or tear down the video session
         * for playback congestion. Use the existing loss/revoke transition. */
        if (c->pending[I30_MIX_MEDIA] >= MUSIC_DEPTH) {
            if (!pump_shared_audio(video)) return 0;
            if (video->revoked_inflight & 1u) return 1;
#ifdef OASIS_REFILL66
            /* The ring head can straddle two 3840-byte WaveOut blocks.
             * Drain only that head. Refill after the last write even if the
             * budget elapsed during the driver call. No unbounded retry. */
            if (c->pending[0]==MUSIC_DEPTH && video->audio_focused && video->audio_output) {
                DWORD began=GetTickCount();
                unsigned need=c->length[0]-c->offset[0]+c->audio.queue.used[0];
                if (need>4096+I30_MIX_BLOCK_BYTES) return 0;
                unsigned budget=need>I30_MIX_BLOCK_BYTES ? 2*SHARED_AUDIO_PERIOD_MS : SHARED_AUDIO_PERIOD_MS;
                o50(90,4,c->media_head,c->pending[0]);
                for(unsigned i=0;i<=budget;i++){
                    if (!still_owns_playback(video)) return yield_preempted_audio(video);
                    if (!pump_shared_audio(video)) return 0;
                    if (video->revoked_inflight & 1u) return 1;
                    if (!video->audio_focused || !video->audio_output) return 0;
                    if (c->pending[0]<MUSIC_DEPTH) break;
                    if (!c->audio.queue.used[0]) {
                        if (!still_owns_playback(video)) return yield_preempted_audio(video);
                        int rc=i30_trial_channels_pump(c,0,send_shared_audio_credit,video);
                        if (rc==I30_ACK_PREEMPTED) return retire_preempted_audio(video);
                        if (rc<0) return 0;
                        if (c->pending[0]<MUSIC_DEPTH) break;
                    }
                    if (i==budget || GetTickCount()-began>=budget)break;
                    Sleep(1);
                }
                o50(91,4,c->pending[0],GetTickCount()-began);
            }
#elif defined(OASIS_RELIEF66)
            /* A new AU is already authenticated. No TLS read is borrowed here.
             * At full capacity only, give WaveOut one block period to release
             * its existing head. Do not reset the busy deadline or issue any
             * credit outside the ordinary mixer path. */
            if (c->pending[0]==MUSIC_DEPTH && video->audio_focused && video->audio_output) {
                DWORD began=GetTickCount();
                o50(90,4,c->media_head,c->pending[0]);
                for (unsigned retry=0; retry<SHARED_AUDIO_PERIOD_MS; ++retry) {
                    if (!still_owns_playback(video)) return yield_preempted_audio(video);
                    if (GetTickCount()-began>=SHARED_AUDIO_PERIOD_MS) break;
                    Sleep(1);
                    if (!pump_shared_audio(video)) return 0;
                    if (video->revoked_inflight & 1u) return 1;
                    if (!video->audio_focused || !video->audio_output) return 0;
                    if (c->pending[0]<MUSIC_DEPTH) break;
                }
                o50(91,4,c->pending[0],GetTickCount()-began);
            }
#endif
            if (c->pending[I30_MIX_MEDIA] >= MUSIC_DEPTH) {
                o50(14,4,1,MUSIC_DEPTH);
#ifdef OASIS_RECOVER51
                /* Release every PCM/decoder lease. Only keep the START ID:
                 * a fresh picture, grant and matching PONG are still required. */
                return retire_preempted_audio(video);
#else
                return lose_audio_focus(video);
#endif
            }
        }
#endif
#ifdef OASIS_COMPACT54
        /* TLS retains the full receive slot. Decode into the free FIFO tail;
         * no slot is published before decode, focus and session checks. */
        unsigned slot = (c->media_head + c->pending[0]) % MUSIC_DEPTH;
#ifdef OASIS_WORK65
        if (!video->aac65) video->aac65 = open65();
        o50(74,4,slot,length);
        return queue65(video->aac65, &video->lc, video->audio_session, slot,
                       message+10, length-10, c->decoded[slot]);
#else
        uint8_t *pcm = (uint8_t *)c->decoded[slot];
        DWORD start = GetTickCount();
#ifdef OASIS_STAGE64
        o50(74,4,slot,length);
#endif
        int bytes = video->lc.step(message+10,length-10,1,c->decoded[slot]);
        if (video->startup_aus < 12) {
            unsigned mask = 0;
            if (video->audio_output)
                for (unsigned i=0; i<I30_PLAYBACK_SLOTS; ++i)
                    if (video->audio_output->slots[i].dwFlags & WHDR_INQUEUE) mask |= 1U << i;
            o50(16, ++video->startup_aus, c->pending[0], mask);
        }
#endif
#else
        /* The decoder copies the compressed AU before producing one block in
         * the same 16 KiB owned receive slot. Queue rotation transfers ownership. */
        uint8_t *pcm = c->receiving[0]+10;
        DWORD start = GetTickCount();
        int bytes = video->lc.step(pcm,length-10,1,(int16_t *)pcm);
#endif
#ifndef OASIS_WORK65
        o50(11,4,bytes,GetTickCount()-start);
        if (bytes != 4096) return 0;
        o50(8,0,1,length-10);
        o50(12,4,0,video->lc.used());
#ifdef OASIS_YIELD51
        if (video->music_without_video < 384U) ++video->music_without_video;
#endif
        return receive_shared_audio(video,I30_MIX_MEDIA,video->audio_session,pcm,4096);
#endif
    }
#else
    /* Never present compressed data to the PCM mixer. Codec-only messages
     * carry no timestamp. DATA carries the normal 8-byte media timestamp. */
    if (code == CODEC || code == DATA) {
        unsigned prefix = code == CODEC ? 2u : 10u;
        if (video->audio_state != STREAMING || length <= prefix ||
            !yield_preempted_audio(video)) return 0;
        if (video->revoked_inflight & 1u) return 1;
        if (!video->audio_focused || i30_projection_surface() != video->window) return 0;
        unsigned bytes = length - prefix;
        const uint8_t *payload = message + prefix;
        unsigned frames = o50_adts(payload, bytes);
        int asc = code == CODEC && o50_asc(payload, bytes);
        o50(8, code, asc ? 0xffffu : frames, bytes);
        if (!asc && (O50_MEDIA_CODEC == 4 ? !frames : (frames || bytes > 1536u)))
            return 0;
        return audio_credit(video);
    }
#endif
#endif
    if (code == DATA) {
#ifdef I30_SHARED_AUDIO
        if (video->usb_audio) {
            int late = late_audio(video, 1U, length);
#ifdef OASIS_MEDIA_REJOIN
            if (late > 0 && video->resume_phase == RESUME_READY &&
                GetTickCount() - video->resume_tick <= 3000U && resume_owner(video)) {
                video->resume_phase = RESUME_OFF;
                if (!start_shared_audio(video, I30_MIX_MEDIA, video->audio_session))
                    return lose_audio_focus(video);
                video->audio_state = STREAMING;
                OutputDebugStringW(L"OASIS38 resumed open media stream.\r\n");
                late = 0;
            }
#endif
            if (late) return late > 0;
        }
#endif
        if (video->audio_state != STREAMING || length <= 10U || (length - 10U) % 4U)
            return 0;
#ifdef I30_PCM_BACKPRESSURE
        if (video->held_pcm || (video->audio_focused && length > 0x4000U))
            return 0;
#endif
        I30_FIELD_COUNT(video->diag, pcm_received, length - 10U);
#ifdef I30_SHARED_AUDIO
        if (video->usb_audio)
            return receive_shared_audio(video, I30_MIX_MEDIA, video->audio_session,
                                        message + 10U, length - 10U);
#endif
        unsigned offset = 10U;
        while (video->audio_focused && offset < length) {
            if (!yield_preempted_audio(video))
                return 0;
            if (!video->audio_focused)
                break;
            if (!video->audio_output) {
                video->audio_output = i30_playback_acquire();
#ifdef OASIS_ROUTE77
                wave_lease77(video);
#endif
                if (!video->audio_output || i30_projection_surface() != video->window) {
                    if (!lose_audio_focus(video))
                        return 0;
                    break;
                }
            }
            unsigned count = length - offset;
            if (count > I30_PLAYBACK_BYTES - video->audio_used)
                count = I30_PLAYBACK_BYTES - video->audio_used;
            const uint8_t *pcm = message + offset;
            offset += count;
            if (count < I30_PLAYBACK_BYTES) {
                if (!video->audio_block) {
                    video->audio_block = LocalAlloc(0, I30_PLAYBACK_BYTES);
                    if (!video->audio_block) {
                        if (!lose_audio_focus(video))
                            return 0;
                        break;
                    }
                }
                memcpy(video->audio_block + video->audio_used, pcm, count);
                video->audio_used += count;
                if (video->audio_used < I30_PLAYBACK_BYTES)
                    continue;
                pcm = video->audio_block;
            }
            /* WaveOut copies into its retained driver-owned slot before queuing. */
            MMRESULT result = submit_pcm(video, pcm, I30_PLAYBACK_BYTES);
            video->audio_used = 0;
            I30_FIELD_COUNT(video->diag, pcm_queued, result == MMSYSERR_NOERROR ? I30_PLAYBACK_BYTES : 0U);
            I30_FIELD_COUNT(video->diag, pcm_busy, result == WAVERR_STILLPLAYING);
#ifdef I30_PCM_BACKPRESSURE
            if (result == WAVERR_STILLPLAYING) {
                /* Only the unsubmitted suffix needs storage. If the last
                 * complete block is already ours, transfer its allocation.
                 * Never retain a pointer into the borrowed message. */
                const unsigned rest = length - offset;
                const unsigned needed = I30_PLAYBACK_BYTES + rest;
                if (!rest && video->audio_block) {
                    video->held_pcm = video->audio_block;
                    video->audio_block = NULL;
                    if (pcm != video->held_pcm)
                        memcpy(video->held_pcm, pcm, I30_PLAYBACK_BYTES);
                } else {
                    video->held_pcm = LocalAlloc(0, needed);
                    if (!video->held_pcm)
                        return lose_audio_focus(video);
                    if (pcm == video->audio_block) {
                        memcpy(video->held_pcm, pcm, I30_PLAYBACK_BYTES);
                        memcpy(video->held_pcm + I30_PLAYBACK_BYTES, message + offset, rest);
                    } else {
                        memcpy(video->held_pcm, pcm, needed);
                    }
                }
                video->held_size = needed;
                video->held_offset = 0;
                video->held_since = GetTickCount();
                return 1;
            }
#endif
#if I30_AA_DIAGNOSTICS
            if (result == MMSYSERR_NOERROR && !video->first_audio_queued) {
                video->first_audio_queued = 1;
                OutputDebugStringW(L"I30_AA_DIAG event=first_pcm_playback_queued\r\n");
            }
#endif
            if (result != MMSYSERR_NOERROR && result != WAVERR_STILLPLAYING) {
                FIELD_EVENT(video, "waveout_error", result, 0);
                if (!lose_audio_focus(video))
                    return 0;
            }
        }
        uint8_t ack[10] = {0x80, 4, 8};
        I30_FIELD_COUNT(video->diag, pcm_unfocused, length - offset);
        uint8_t *end = put_varint(ack + 3, video->audio_session);
        *end++ = 16;
        *end++ = 1;
        return wire->send(wire->context, channel, 0, ack, (unsigned)(end - ack));
    }
    int present = fields(message + 2, length - 2, &one, &two);
    if (present < 0)
        return 0;
    if (code == SETUP && (present & 1) && one == O50_MEDIA_CODEC &&
        (video->audio_state == OPENED || video->audio_state == CONFIGURED)) {
        const uint8_t config[] = {0x80, 3, 8, 2, 16, 1, 26, 1, 0};
        video->audio_state = CONFIGURED;
        return wire->send(wire->context, channel, 0, config, sizeof(config));
    }
    if (code == START && present == 3 && !(one & 0x80000000U) && !two && video->audio_state == CONFIGURED) {
#ifdef I30_FIELD_ACCEL_DETAIL
        FIELD_EVENT(video, "music_start", video->audio_focused, video->music_wait ?
                    GetTickCount() - video->music_wait_tick : 0xffffffffU);
        video->music_wait = 0;
#endif
#ifdef I30_SHARED_AUDIO
        if (video->usb_audio && !start_shared_audio(video, I30_MIX_MEDIA, one))
            return 0;
#endif
        video->audio_session = one;
        video->audio_state = STREAMING;
        return 1;
    }
    if (code == STOP) {
#ifdef I30_FIELD_ACCEL_DETAIL
        video->music_wait = 0;
        FIELD_EVENT(video, "music_stop", video->audio_state, video->audio_focused);
#endif
        if (video->audio_state != STREAMING)
            return 1;
#ifdef I30_SHARED_AUDIO
        if (video->usb_audio) {
            stop_shared_audio(video, 1U);
            return 1;
        }
#endif
        /* Retain the configured channel while returning the device and its queued PCM. */
        video->audio_state = CONFIGURED;
        return release_audio_output(video) || lose_audio_focus(video);
    }
    return 0;
}

#ifdef I30_SHARED_AUDIO
#ifdef OASIS_PROMPT92
/* After a rejection only. Record the queue/lease condition at the failure,
 * never payload, size, session, timestamps, phone or key material. */
static unsigned prompt_status92(const Projection *v, unsigned flags, unsigned code, unsigned size)
{
    const I30TrialChannels *c = v->shared_audio;
    if (flags || code != DATA) return 1;
    if (size <= 10U || (size & 1U) || size > I30_TRIAL_PACKET_MAX) return 2;
    if (v->guidance_state != STREAMING) return 3;
    if (!v->audio_focused || !v->audio_output) return 4;
    if (!c || c->ack_failed || c->audio.output_in_progress ||
        !c->audio.streaming[1] || c->audio.session[1] != v->guidance_session) return 5;
    if (c->pending[1] >= PROMPT_DEPTH59 || c->guide_bytes > sizeof(c->prompt) - (size-10U)) return 6;
    return 7;
}
#endif

#ifdef OASIS_FLOW94
#include "experiments/flow94.h"
#endif

#ifdef OASIS_PC_IDLE191
/* STOP ends the stream, not necessarily the driver's last DMA. Never use
 * waveOutReset as a drain. Only retire an already returned lease. */
static int drain_guide191(Projection *v)
{
    I30Playback *out = v->audio_output;
    I30TrialChannels *c = v->shared_audio;
    if (!v->guide_stopped191 || !v->external91 || !v->audio_focused || !out ||
        !c || v->guidance_state == STREAMING || v->audio_state == STREAMING ||
        c->audio.output_in_progress || c->pending[0] || c->pending[1] ||
        c->audio.queue.used[0] || c->audio.queue.used[1] ||
        !out->handle || out->closing || out->reset_done || out->can_submit || out->submit_context ||
        out->prepared != (1U << I30_SLOT_COUNT(out))-1U)
        return 1;
    for (unsigned i = 0; i < I30_SLOT_COUNT(out); ++i) {
        const volatile WAVEHDR *slot = &out->slots[i];
        DWORD flags = slot->dwFlags;
        if (!(flags & WHDR_PREPARED) || (flags & WHDR_INQUEUE) ||
            ((out->submitted_mask & (1U << i)) && !(flags & WHDR_DONE)))
            return 1;
    }
    v->guide_stopped191 = 0;
    return release_audio_output(v) || lose_audio_focus(v);
}
#endif

static int guidance_message(Projection *video, unsigned flags, unsigned code,
                            const uint8_t *message, unsigned length)
{
    const unsigned channel = I30_PROJECTION_GUIDANCE_CHANNEL;
    uint32_t one = 0, two = 0;
    int present;
    if (length < 2U) return 0;
#ifdef OASIS_PC_RESERVE205
    /* Only an immediately following START can cross a clean return of
     * the split lease. This is not a grant. Any intervening operation
     * (including a focus request) cancels the one-packet allowance. */
    const int handoff = video->guide_handoff;
    video->guide_handoff = GUIDE_NONE;
#endif
    if ((flags == CONTROL && code == CLOSE) || (!flags && code == STOP)) {
        video->revoked_inflight &= ~2U;
#ifdef OASIS_PC_IDLE191
        /* CLOSE can terminate a live prompt without a preceding STOP. */
        if (video->external91 && video->guidance_state == STREAMING && video->audio_output)
            video->guide_stopped191 = 1;
#endif
    }
    if (flags == CONTROL) {
        if (code == CLOSE) {
            stop_shared_audio(video, 2U);
            video->guidance_state = ADVERTISED;
            return 1;
        }
        if (code != OPEN || video->guidance_state != ADVERTISED ||
            fields(message + 2, length - 2, &one, &two) != 3 || two != channel) return 0;
        const uint8_t accepted[] = {0, 8, 8, 0};
        video->guidance_state = OPENED;
        return video->wire->send(video->wire->context, channel, CONTROL, accepted, sizeof(accepted));
    }
    if (flags || video->guidance_state == ADVERTISED) return 0;
    if (code == DATA) {
        int late = late_audio(video, 2U, length);
        if (late) return late > 0;
#ifdef OASIS_PC_RESERVE205
        /* late_audio has checked framing and mono sample alignment. If the
         * first DATA beat the new grant, retire this prompt only. There
         * is no output, credit or retained PCM. Require another START. */
        if (handoff == GUIDE_BEFORE_GAIN && video->guidance_state == STREAMING &&
            !video->audio_focused && !video->audio_output && !video->revoked_inflight &&
            !video->close_pending && !video->goodbye_sent) {
            stop_shared_audio(video, 2U);
            return 1;
        }
#endif
    }
    if (code == DATA)
        return video->guidance_state == STREAMING && length > 10U &&
               receive_shared_audio(video, I30_MIX_GUIDANCE, video->guidance_session,
                                    message + 10U, length - 10U);
    present = fields(message + 2, length - 2, &one, &two);
    if (present < 0) return 0;
    if (code == SETUP && (present & 1) && one == 1U &&
        (video->guidance_state == OPENED || video->guidance_state == CONFIGURED)) {
        const uint8_t config[] = {0x80, 3, 8, 2, 16, 1, 26, 1, 0};
        video->guidance_state = CONFIGURED;
        return video->wire->send(video->wire->context, channel, 0, config, sizeof(config));
    }
    if (code == START && present == 3 && !(one & 0x80000000U) && !two &&
        video->guidance_state == CONFIGURED) {
#ifdef OASIS_PC_IDLE191
        video->guide_stopped191 = 0;
        /* Reuse only the peer's still-valid grant. An open is not a
         * grant, and a preempted or failed open cannot consume a credit. */
        if (video->external91 && video->audio_focused && !video->audio_output) {
            if (video->window && i30_projection_surface() == video->window &&
                !video->close_pending && !video->goodbye_sent) {
#ifdef OASIS_PC_RESERVE205
                video->audio_output = video->external91 ? i30_playback_acquire_guide() : i30_playback_acquire();
#else
                video->audio_output = i30_playback_acquire();
#endif
                wave_lease77(video);
            }
            if (!video->audio_output || i30_projection_surface() != video->window) {
                video->revoked_inflight |= 2U;
                return lose_audio_focus(video);
            }
        }
#endif
        if (!start_shared_audio(video, I30_MIX_GUIDANCE, one)) return 0;
#ifdef OASIS_PC_RESERVE205
        /* A fresh START has just initialized a clean per-stream queue. */
        if (handoff == GUIDE_RETURNED && !video->audio_focused)
            video->guide_handoff = GUIDE_BEFORE_GAIN;
#endif
        video->guidance_session = one;
        video->guidance_state = STREAMING;
        return 1;
    }
    if (code == STOP) { stop_shared_audio(video, 2U); return 1; }
    return 0;
}
#endif
#endif

#ifdef I30_CE_WAVE_CAPTURE
static void stop_microphone(Projection *video)
{
    video->mic_active = video->mic_pending = 0;
    if (video->mic_input) {
        MMRESULT result = i30_capture_release(video->mic_input);
        if (result != MMSYSERR_NOERROR)
            OutputDebugStringW(L"i30 CE capture close pending; retaining wave buffers.\r\n");
        FIELD_EVENT(video, "wavein_close", result, 0);
        video->mic_input = 0;
    }
}

static int capture_allowed(const Projection *video)
{
    /* Channel discovery and SETUP are also needed on the stock Bluetooth
     * route. Only the user's USB audio selection permits taking WaveIn. */
#if defined(OASIS_EXTERNAL91) || defined(OASIS_PC_SPLIT190)
    if (video->external91) return 0;
#endif
    if (!video->usb_audio || !video->microphone || !video->mic_frame_ready || video->state != STREAMING ||
        video->granted_focus != PROJECTED || !video->window ||
        i30_projection_surface() != video->window)
        return 0;
#ifdef I30_VIRTUAL_LCD_BENCH
    return 1;
#else
    /* A hidden surface may be ready to draw the first frame after resume. */
    return IsWindowVisible(video->window) != 0;
#endif
}

static int pump_microphone(Projection *video)
{
    if (!video->mic_active)
        return 1;
    if (!capture_allowed(video)) {
        stop_microphone(video);
        return 1;
    }
    if (video->mic_pending)
        return 1;
    uint8_t frame[10U + I30_CAPTURE_BYTES] = {0, 0};
    DWORD recorded;
    MMRESULT result = i30_capture_read(video->mic_input, frame + 10U, I30_CAPTURE_BYTES, &recorded);
    if (result != MMSYSERR_NOERROR) {
        FIELD_EVENT(video, "wavein_error", result, 0);
        stop_microphone(video);
        return 1;
    }
    /* Even an empty WaveIn poll can span a stock/rear display transition. */
    if (!capture_allowed(video)) {
        stop_microphone(video);
        return 1;
    }
    if (!recorded)
        return 1;
    uint64_t stamp = (uint64_t)GetTickCount() * 1000U;
    if (stamp <= video->mic_stamp)
        stamp = video->mic_stamp + 20000U;
    video->mic_stamp = stamp;
    for (unsigned i = 0; i < 8; ++i)
        frame[9U - i] = (uint8_t)(stamp >> (i * 8U));
    video->mic_pending = 1;
    if (!video->wire->send(video->wire->context, I30_PROJECTION_MIC_CHANNEL, 0, frame, 10U + recorded))
        return 0;
    I30_FIELD_COUNT(video->diag, mic_sent, recorded);
    return 1;
}

#ifdef I30_MIC_DIRECT_TRIAL
#ifndef I30_VIRTUAL_LCD_BENCH
#error The direct-request trial is limited to a virtual receiver.
#endif
/* Single fixed PCM source, no echo or noise processing. The trial requires
 * explicit positive credit but still keeps at most one frame outstanding. */
static int direct_microphone_request(const uint8_t *bytes, unsigned size)
{
    unsigned seen = 0;
    while (size) {
        uint32_t tag, value;
        if (!take_varint(&bytes, &size, &tag) || tag < 8U || tag > 32U || (tag & 7U) ||
            !take_varint(&bytes, &size, &value))
            return 0;
        unsigned bit = 1U << (tag / 8U - 1U);
        if (seen & bit)
            return 0;
        seen |= bit;
        if (tag == 32U) {
            if (!value || value > 0x7fffffffU)
                return 0;
        } else if (value != (tag == 8U ? 1U : 0U))
            return 0;
    }
    return (seen & 9U) == 9U;
}
#endif

static int microphone_message(Projection *video, unsigned flags, unsigned code,
                              const uint8_t *message, unsigned length)
{
    const I30SecureChannel *wire = video->wire;
    const unsigned channel = I30_PROJECTION_MIC_CHANNEL;
    uint32_t one = 0, two = 0;
    int present = fields(message + 2, length - 2, &one, &two);
    if (flags == CONTROL) {
        if (code == CLOSE) {
            stop_microphone(video);
            video->mic_state = ADVERTISED;
            return 1;
        }
        if (code != OPEN || present != 3 || two != channel || video->mic_state != ADVERTISED)
            return 0;
        const uint8_t accepted[] = {0, 8, 8, 0};
        video->mic_state = OPENED;
        OutputDebugStringW(L"i30 CE PCM microphone channel opened.\r\n");
        return wire->send(wire->context, channel, CONTROL, accepted, sizeof(accepted));
    }
    if (flags || present < 0 || video->mic_state == ADVERTISED)
        return 0;
    if (code == SETUP && (present & 1) && one == 1U && !video->mic_active) {
        const uint8_t config[] = {0x80, 3, 8, 2, 16, 1, 26, 1, 0};
        video->mic_state = CONFIGURED;
        return wire->send(wire->context, channel, 0, config, sizeof(config));
    }
    if (code == STOP) {
        stop_microphone(video);
        return 1;
    }
    if (code == 0x8004U) {
        if (present == 3 && one == video->mic_session && two && video->mic_pending) {
            I30_FIELD_COUNT(video->diag, mic_acks, 1);
            video->mic_pending = 0;
        }
        return 1;
    }
    if (code != 0x8005U)
        return 0;
#ifdef I30_FIELD_ACCEL_DETAIL
    FIELD_EVENT(video, "mic_request", video->mic_state, (uint32_t)present);
#endif
    int accepted = 1;
    if (!one) {
        stop_microphone(video);
    } else if (one != 1U || !capture_allowed(video)) {
        stop_microphone(video);
        accepted = 0;
#ifdef I30_FIELD_ACCEL_DETAIL
        FIELD_EVENT(video, "mic_open_gate", video->mic_state, accepted);
#endif
#ifdef I30_MIC_DIRECT_TRIAL
    } else if (video->mic_state == OPENED &&
               !direct_microphone_request(message + 2U, length - 2U)) {
        stop_microphone(video);
        accepted = 0;
#ifdef I30_FIELD_ACCEL_DETAIL
        FIELD_EVENT(video, "mic_open_gate", video->mic_state, accepted);
#endif
#endif
    } else if (!video->mic_active) {
        accepted = video->mic_state == CONFIGURED;
#ifdef I30_MIC_DIRECT_TRIAL
        if (video->mic_state == OPENED)
            accepted = 1;
#endif
#ifdef I30_FIELD_ACCEL_DETAIL
        FIELD_EVENT(video, "mic_open_gate", video->mic_state, accepted);
#endif
        if (accepted) {
            video->mic_input = i30_capture_acquire();
            accepted = video->mic_input != NULL && capture_allowed(video);
#ifdef I30_FIELD_ACCEL_DETAIL
            FIELD_EVENT(video, "mic_device", video->mic_input != NULL, accepted);
#endif
            if (!accepted)
                stop_microphone(video);
            if (accepted) {
                ++video->mic_session;
                video->mic_active = 1;
            }
        }
    }
    uint8_t reply[13] = {0x80, 6, 8};
    FIELD_EVENT(video, "aa_microphone", one, accepted);
    uint8_t *end = put_varint(reply + 3, accepted ? 0 : (uint64_t)-254);
    if (accepted && video->mic_active) {
        *end++ = 16;
        end = put_varint(end, video->mic_session);
    }
    return wire->send(wire->context, channel, 0, reply, (unsigned)(end - reply));
}
#endif

#ifdef I30_VIDEO_WORKER
static int poll_worker(Projection *video);
#endif

#ifdef OASIS_PUMP65
static int poll_projection(void *context);

/* IN is still in progress. Let the USB event wait overlap a running decoder,
 * but keep the blocking publication barrier before dispatch, focus or ACK. */
static int wait_in65(void *context)
{
    Projection *v = context;
#ifdef OASIS_PUBLISH66
    /* Don't lend the receive window to a second job behind a backlog. */
    if (v->shared_audio && v->shared_audio->pending[0]>=2) return poll_projection(v);
#endif
    if (!collect65(v,0)) return 0;
    if (v->aac65 && v->aac65->pending) return 1;
    return poll_projection(v);
}
#ifdef OASIS_PUBLISH66
#include "experiments/publish66.h"

I30ReadPoll i30_body_poll66(I30ReadPoll poll, void *context)
{
    if (poll!=wait_in65 || !context) return 0;
    Projection *v=context;
    return v->aac65 && v->aac65->pending ? publish66 : 0;
}
#endif
#endif

#ifdef OASIS_FAIR144
#include "experiments/serial144.h"
#endif

static int poll_projection(void *context)
{
    Projection *video = context;
#ifdef OASIS_WORK65
    if (!collect65(video,250)) return 0;
#endif
#ifdef OASIS_GRACE19
    if (local_exit_pending(video)) {
#ifdef I30_VIDEO_WORKER
        if (video->worker.pending && !video->goodbye_sent) {
            if (!poll_worker(video))
                return 0;
            if (video->worker.pending)
                return 1;
        }
#endif
#ifdef OASIS_EXIT55
        if (!video->goodbye_sent) o50(17,0,2,0);
#endif
        return send_local_exit(video);
    }
#endif
    /* Yield the overlay before a wave driver can block in reset or close. */
    if (!update_focus(video->wire, video, 1))
        return 0;
#ifdef OASIS_IDLE62
    uint32_t tag=quiet62(&video->quiet,GetTickCount(),
        video->link61 && video->state==CONFIGURED && video->requested_focus==PROJECTED &&
        video->granted_focus==NATIVE && !video->goodbye_sent &&
        i30_projection_surface()!=video->window);
    if (tag) {
        uint8_t ping[8]={0,PING,8};
        uint8_t *end=put_varint(ping+3,tag);
        if (end!=ping+8 || !video->wire->send(video->wire->context,0,0,ping,sizeof ping))return 0;
        OutputDebugStringW(L"O62 quiet ping\r\n");
    }
#endif
#ifdef I30_CE_WAVE_NATIVE
    if (!yield_preempted_audio(video))
        return 0;
#ifdef I30_SHARED_AUDIO
#ifdef OASIS_MEDIA_REJOIN
#ifdef OASIS_FOCUS57
    if (!restore_media_focus57(video)) return 0;
#endif
    if (!media_barrier(video)) return 0;
#endif
    if (!pump_shared_audio(video))
        return 0;
#ifdef OASIS_PC_IDLE191
    if (!drain_guide191(video)) return 0;
#endif
#ifdef OASIS_YIELD51
    /* Explicit PC-only isolation test. Release only the audio lease once,
     * without any VIDEO_FOCUS request, camera, touch or fake peer event. */
    if (!video->tested_loss && video->music_without_video >= 384U &&
        video->lc.active && video->audio_state == STREAMING && video->audio_focused &&
        video->audio_output && video->shared_audio && !video->close_pending &&
        video->guidance_state != STREAMING && !video->shared_audio->pending[1] &&
        video->state == STREAMING && video->granted_focus == PROJECTED &&
        video->window && i30_projection_surface() == video->window) {
        video->tested_loss = 1;
        o50(15,4,1,0);
        return retire_preempted_audio(video);
    }
#endif
#endif
#ifdef I30_FIELD_ACCEL_DETAIL
    check_music_start(video);
#endif
#ifdef I30_PCM_BACKPRESSURE
    if (!pump_audio_credit(video))
        return 0;
#endif
#endif
#ifdef I30_PROJECTION_NIGHT_SENSOR
    if (video->sensor_subscribed && !sample_night_mode(video, 0))
        return 0;
#endif
#ifdef I30_CE_WAVE_CAPTURE
    if (!pump_microphone(video))
        return 0;
#endif
#ifdef I30_VIDEO_WORKER
#ifdef OASIS_FAIR144
    if (video->worker.pending &&
#ifndef OASIS_LOOK149
        video->busy_deadline &&
#endif
        defer_present144(video,GetTickCount()) &&
        WaitForSingleObject(video->worker.thread,0)==258U) {
        o50(132,3,video->audio_output->cursor,0);
    } else
#endif
    if (!poll_worker(video))
        return 0;
#endif
    return offer_stock_focus(video) && poll_touch(video);
}

static int control(const I30SecureChannel *wire, Projection *video, unsigned code,
                   uint8_t *message, unsigned length)
{
    const uint8_t accepted[] = {0, 8, 8, 0};
    uint32_t priority = 0, service = 0;
    if (code == CLOSE) {
        reset_video(video);
        video->state = ADVERTISED;
        return 1;
    }
    if (code != OPEN || fields(message + 2, length - 2, &priority, &service) != 3 ||
        service != VIDEO_CHANNEL || video->state != ADVERTISED)
        return 0;
    video->state = OPENED;
    OutputDebugStringW(L"i30 CE video channel opened.\r\n");
    return wire->send(wire->context, VIDEO_CHANNEL, CONTROL, accepted, sizeof(accepted));
}

#ifdef OASIS_FUSION58
#include "experiments/decoder58.h"
#endif
static int paint_packet(const I30SecureChannel *wire, Projection *video, unsigned code,
                        uint8_t *message, unsigned length)
{
#ifdef OASIS_YIELD51
    if (code == DATA) video->music_without_video = 0;
#endif
    const unsigned prefix = code == DATA ? 10U : 2U;
    uint8_t ack[10] = {0x80, 4, 8};
    unsigned end = 3;
    uint32_t session = video->session;
    if (video->state != STREAMING || length <= prefix) {
#ifdef OASIS_MEDIA_REJOIN
        OutputDebugStringW(L"OASIS38 video inactive or short.\r\n");
#endif
        return 0;
    }
#ifdef I30_CE_DDRAW_OUTPUT
    const I30VideoTarget target = {video, begin_ddraw_fallback, end_ddraw_fallback, present_i420
#ifdef I30_CE_DSP_VIDEO
                                   , present_uyvy
#endif
#ifdef I30_WORKER_VIDEO_LEASE
                                   , 0
#endif
#ifdef OASIS_DEV47
                                   , 0
#endif
    };
#else
    const I30VideoTarget target = {video->window, begin_paint, end_paint};
#endif
    int can_paint = video->granted_focus != NATIVE && i30_projection_surface() == video->window;
#ifdef I30_FIELD_ACCEL_DETAIL
    uint32_t frame_started = i30_field_decode_start(video->diag);
#endif
#if defined(I30_VIDEO_WORKER) && !defined(OASIS_SPLIT70)
    int rendered;
    if (video->worker.thread) {
        if (message)
#if defined(I30_WORKER_EXCHANGE) || defined(OASIS_DEV48)
            return submit_worker(video, code, message, prefix, length - prefix, can_paint);
#else
            return submit_worker(&video->worker, code, message + prefix, length - prefix, can_paint);
#endif
        /* The owner consumed done. The access unit has not changed session. */
#ifdef I30_FIELD_ACCEL_DETAIL
        frame_started = video->worker.submitted;
#endif
        rendered = video->worker.rendered;
        can_paint = can_paint && video->worker.can_paint &&
                    WaitForSingleObject(video->worker.revoked, 0) == 258U;
        /* A completed blit from a revoked lease cannot authorize the new
         * surface or microphone. Keep decode errors and return frame credit. */
        if (rendered > 0 && !can_paint)
            rendered = 0;
    } else
        rendered = i30_video_push(video->decoder, can_paint ? &target : 0, message + prefix, length - prefix);
#else
#ifdef OASIS_FUSION58
    int admitted =
#ifdef OASIS_SPLIT70
        !message ||
#endif
        admit58(&video->params58, &video->ready58, message + prefix, length - prefix);
    if (!admitted)
        OutputDebugStringW(L"F58 wait IDR\r\n");
    int rendered;
#ifdef OASIS_SPLIT70
    VideoWorker *w = &video->worker;
    if (w->thread && admitted && message)
        return submit_worker(video, code, message, prefix, length-prefix, can_paint);
    if (!message) {
        can_paint = can_paint && w->can_paint && WaitForSingleObject(w->revoked,0)==258U;
        rendered = w->rendered < 0 ? -1 : 0;
#ifdef OASIS_PLANE89
        if (w->format==3) return 0;
#endif
        if (w->rendered > 0 && can_paint && w->format) {
            const uint8_t *pixels = (const uint8_t *)(w->snapshot+1);
#ifdef OASIS_SCAN127
            o50(128,3,w->format,0);
#endif
            int result = w->format==1 ? present_uyvy(video,w->snapshot,pixels)
                                      : present_i420(video,w->snapshot,pixels);
#ifdef OASIS_SCAN127
            o50(129,3,w->format,(unsigned)result);
#endif
#ifdef OASIS_PLANE89
#ifdef OASIS_PACK106
            if (!result && w->format==1 && video->window &&
                video->granted_focus!=NATIVE && i30_projection_surface()==video->window &&
                restore106(w) && video->granted_focus!=NATIVE &&
                i30_projection_surface()==video->window &&
                WaitForSingleObject(w->revoked,0)==258U)
                result=present_ddraw(video,w->snapshot,pixels,I30_DDRAW_FRAME_TAG);
#endif
            if (!result && w->format==2 && video->window &&
                video->granted_focus!=NATIVE && i30_projection_surface()==video->window &&
                WaitForSingleObject(w->revoked,0)==258U)
                rendered=i30_repaint89(video->decoder,&target,w->snapshot,pixels);
            else
                rendered=result>0 ? 1 : 0;
#else
            rendered = result>0 ? 1 : result<0 ? 0 : -1;
#endif
        }
    } else
#endif
    rendered = admitted ? i30_video_push(video->decoder, can_paint ? &target : 0,
                                              message + prefix, length - prefix) : 0;
#ifdef OASIS_OBSERVE61
    /* i30_video_push still consumes references with a NULL target. Never
     * publish a decoder or enable input after losing the surface mid-call. */
    if (admitted && rendered >= 0 && video->acceleration == I30_ACCEL_DSP && !can_paint)
        OutputDebugStringW(L"O61 DSP no target\r\n");
    if (can_paint && (!video->window || i30_projection_surface() != video->window)) {
        can_paint = 0;
        if (rendered > 0) rendered = 0;
        OutputDebugStringW(L"O61 lost target\r\n");
    }
    if (!can_paint) clear61(&video->mode61);
#endif
    if (rendered > 0 && can_paint && video->ready58) {
#ifdef OASIS_STATUS61
        if (!video->mode61 && video->link61 && video->granted_focus == PROJECTED &&
            i30_projection_surface() == video->window &&
            (video->acceleration == I30_ACCEL_DSP || video->acceleration == I30_ACCEL_DDRAW)) {
            video->mode61 = publish61(video->acceleration == I30_ACCEL_DSP ?
                                       L"OASIS.61.DSP" : L"OASIS.61.SW");
            if (video->mode61) OutputDebugStringW(video->acceleration == I30_ACCEL_DSP ?
                L"O61 DSP visible\r\n" : L"O61 SW visible\r\n");
        }
#endif
        video->shown58 = 1;
        OutputDebugStringW(video->acceleration == I30_ACCEL_DSP ?
                           L"F58 X frame\r\n" : L"F58 D frame\r\n");
    }
#else
    int rendered = i30_video_push(video->decoder, can_paint ? &target : 0, message + prefix, length - prefix);
#endif
#endif
#ifdef I30_FIELD_ACCEL_DETAIL
    if (rendered > 0 && video->diag && video->diag->file) {
        uint32_t elapsed = GetTickCount() - frame_started;
        I30_FIELD_COUNT(video->diag, frame_latency_samples, 1);
        I30_FIELD_COUNT(video->diag, frame_latency_ms, elapsed);
        if (elapsed > video->diag->frame_latency_max)
            video->diag->frame_latency_max = elapsed;
    }
#endif
    if (rendered < 0) {
#ifdef OASIS_MEDIA_REJOIN
        OutputDebugStringW(L"OASIS38 video push failed.\r\n");
#endif
        FIELD_EVENT(video, "video_packet_error", code, length - prefix);
        return 0;
    }
#ifdef I30_DEVICE_ROUTE_STATUS
    observe_frame165(video, rendered, can_paint);
#endif
    if (rendered > 0) {
#ifdef I30_FIELD_DIAGNOSTICS
        video->diag_presented += (unsigned)rendered;
#endif
        ++video->frames_presented;
#if I30_AA_DIAGNOSTICS
        if (video->frames_presented == 1U || video->frames_presented % 30U == 0U) {
            OutputDebugStringW(L"I30_AA_DIAG event=video_packet_rendered\r\n");
            debug_number(L"I30_AA_DIAG guest_tick=", GetTickCount());
            debug_number(L"I30_AA_DIAG rendered_packets=", video->frames_presented);
        }
#endif
    }
#ifdef I30_CE_WAVE_CAPTURE
    if (rendered > 0 && can_paint && video->granted_focus == PROJECTED)
        video->mic_frame_ready = 1;
#endif
#ifdef I30_RETURN15_TRIAL
    /* A new START without a usable focus can keep an old AA picture
     * on screen forever. Leave the stock-map watchdog armed until a
     * new frame actually reaches the still-authorized surface. */
    if (video->await_restart_picture && rendered > 0 && can_paint &&
        video->window && i30_projection_surface() == video->window) {
#ifdef OASIS_CLAIM56
        // If timeout already committed, do not report a concurrent resume.
        // Unavailable claim falls back to the 55 frame validation.
        if (video->stop_claim && !i30_take_stop(video->stop_claim))
            goto credit_frame56;
#endif
        if (!EventModify(video->video_stopped, 2U))
            return 0;
        video->await_restart_picture = 0;
#ifndef OASIS_A009
        OutputDebugStringW(L"OASIS16 restart picture accepted\r\n");
#endif
    }
#endif
#ifdef OASIS_MEDIA_REJOIN
    if (rendered > 0 && can_paint && video->granted_focus == PROJECTED &&
        i30_projection_surface() == video->window) {
        video->resume_picture = 1;
#ifdef OASIS_OWNER54
        video->input_picture = 1;
#endif
    }
#endif
    if (rendered && !video->rendered) {
        video->rendered = 1;
        wire->presented(wire->context);
        OutputDebugStringW(L"i30 CE projection frame presented.\r\n");
#if I30_AA_DIAGNOSTICS
        OutputDebugStringW(L"I30_AA_DIAG event=first_frame_presented\r\n");
#endif
    }
#ifdef OASIS_CLAIM56
credit_frame56: /* Still acknowledge the completed video packet normally. */
#endif
    while (session >= 128U) {
        ack[end++] = (uint8_t)(session | 128U);
        session >>= 7;
    }
    ack[end++] = (uint8_t)session;
    ack[end++] = 16;
    ack[end++] = 1;
    I30_FIELD_COUNT(video->diag, stages.video_bytes, length - prefix);
    I30_STAGE_BEGIN(ack_tick, video->diag);
    int acknowledged = wire->send(wire->context, VIDEO_CHANNEL, 0, ack, end);
    I30_STAGE_END(ack_tick, video->diag, ack_ms);
#ifdef I30_VID1_STREAM23
    if (acknowledged)
        OutputDebugStringW(L"VID23 ACK\r\n");
#endif
#ifdef OASIS_MEDIA_REJOIN
    if (!acknowledged) OutputDebugStringW(L"OASIS38 video credit failed.\r\n");
#endif
    return acknowledged;
}

#ifdef I30_VIDEO_WORKER
static int poll_worker(Projection *video)
{
    VideoWorker *job = &video->worker;
    if (!job->pending)
        return 1;
    uint32_t status = WaitForSingleObject(job->done, 0);
    if (status == 258U)
        return WaitForSingleObject(job->thread, 0) == 258U;
    if (status != 0)
        return 0;
#ifdef I30_FIELD_ACCEL_DETAIL
    if (job->counters.measure_only) {
        I30FieldDiag *out = video->diag, *in = &job->counters;
        out->decode_calls += in->decode_calls;
        out->decode_ms += in->decode_ms;
        out->stages.bgra_ms += in->stages.bgra_ms;
        out->stages.gdi_ms += in->stages.gdi_ms;
        out->software_pictures += in->software_pictures;
        out->suppressed += in->suppressed;
        out->dropped += in->dropped;
        *in = (I30FieldDiag){.measure_only = 1};
    }
#endif
    job->pending = 0;
#ifdef OASIS_DEV49
    /* The done event transfers ownership back. Do not circulate a rejected
     * multi-megabyte AU through both slots for the rest of the session. */
    if (job->size > I30_SCALAR_PACKET_LIMIT && !LocalFree(job->data)) {
        job->data = 0;
        job->capacity = 0;
    }
#endif
#ifdef OASIS_SCAN127
    o50(130,3,job->format,0);
    const int accepted=paint_packet(video->wire,video,job->code,0,job->size+(job->code==DATA ? 10U : 2U));
    o50(131,3,job->format,(unsigned)accepted);
    return accepted;
#else
    return paint_packet(video->wire, video, job->code, 0, job->size + (job->code == DATA ? 10U : 2U));
#endif
}
#endif

static int media(const I30SecureChannel *wire, Projection *video, unsigned code,
                 uint8_t *message, unsigned length)
{
    uint32_t one = 0, two = 0;
    if (code == DATA || code == CODEC) {
#ifdef I30_VIDEO_WORKER
        /* Our video window is one. Serialize a second arrival without skipping
         * references or issuing credit for unfinished work. */
        while (video->worker.pending) {
            if (!poll_projection(video)) {
#ifdef OASIS_MEDIA_REJOIN
                OutputDebugStringW(L"OASIS38 video serialized poll failed.\r\n");
#endif
                return 0;
            }
            if (video->worker.pending)
                Sleep(1);
        }
#endif
#ifdef OASIS_GRACE19
        if (video->goodbye_sent)
            return 1;
#endif
        return paint_packet(wire, video, code, message, length);
    }
#ifdef I30_UI_CONFIG_EXPERIMENT
    /* A request in this direction is a peer mistake, not a reason to end a
     * healthy projection. The reply is the phone's answer to our request. */
    if (code == UPDATE_UI_CONFIG_REQUEST)
        return 1;
    if (code == UPDATE_UI_CONFIG_REPLY) {
        receive_ui_config_reply(video, message, length);
        return 1;
    }
#endif
    int present = fields(message + 2, length - 2, &one, &two);
    if (present < 0 || video->state == ADVERTISED)
        return 0;
    switch (code) {
    case SETUP: {
        const uint8_t config[] = {0x80, 3, 8, 2, 16, 1, 26, 1, 0};
#ifdef I30_RETURN15_TRIAL
#ifdef I30_TRACE16
        OutputDebugStringW(L"OASIS16 video SETUP\r\n");
#endif
        video->return15 = R15_NONE;
#endif
        if (!(present & 1) || one != H264_BASELINE ||
            (video->state != OPENED && video->state != CONFIGURED))
            return 0;
        video->state = CONFIGURED;
        return wire->send(wire->context, VIDEO_CHANNEL, 0, config, sizeof(config));
    }
    case START:
        if (present != 3 || (one & 0x80000000U) || two || video->state != CONFIGURED)
            return 0;
#ifdef I30_RUNTIME_ACCELERATION
#ifdef OASIS_FUSION58
        /* STOP already yielded DirectDraw, retired the old synchronous
         * decoder and cleared input. Never change a live reference chain. */
        if (video->decoder)
            return 0;
        if (video->alternate58 && video->shown58)
            video->acceleration = video->acceleration == I30_ACCEL_DSP ? I30_ACCEL_DDRAW : I30_ACCEL_DSP;
#ifdef OASIS_STATUS61
        clear61(&video->mode61);
#endif
        video->shown58 = video->params58 = video->ready58 = 0;
        OutputDebugStringW(video->acceleration == I30_ACCEL_DSP ?
                           L"F58 X start\r\n" : L"F58 D start\r\n");
#endif
        video->decoder = i30_video_open_selected(video->acceleration);
#else
        video->decoder = i30_video_open();
#endif
        if (!video->decoder)
            return 0;
#ifdef I30_VIDEO_WORKER
        start_worker(video);
#endif
#ifdef I30_FIELD_DIAGNOSTICS
#ifdef I30_VIDEO_WORKER
#ifdef I30_FIELD_ACCEL_DETAIL
        if (video->worker.thread && video->diag->file) {
            video->worker.counters.measure_only = 1;
            i30_video_measure(video->decoder, &video->worker.counters);
        }
#endif
        if (!video->worker.thread && video->diag->file)
#else
        if (video->diag->file)
#endif
            i30_video_measure(video->decoder, video->diag);
#endif
#ifdef I30_RETURN15_TRIAL
#ifdef I30_TRACE16
        OutputDebugStringW(video->requested_focus ? L"OASIS16 START request\r\n" :
                           L"OASIS16 START empty\r\n");
#endif
        if (video->return15 == R15_WAIT_START) {
            video->return15 = R15_NONE;
            if (!video->requested_focus && video->granted_focus == NATIVE && return15_valid(video)) {
                OutputDebugStringW(L"R15: START on authorized surface.\r\n");
                video->requested_focus = PROJECTED;
                if (!update_focus(wire, video, 1))
                    return 0;
            }
        }
#endif
        video->session = one;
        video->state = STREAMING;
#ifndef I30_RETURN15_TRIAL
        if (video->video_stopped)
            EventModify(video->video_stopped, 2U);
#endif
        OutputDebugStringW(L"i30 CE H.264 video stream started.\r\n");
#if I30_AA_DIAGNOSTICS
        OutputDebugStringW(L"I30_AA_DIAG event=media_start_accepted\r\n");
        debug_number(L"I30_AA_DIAG guest_tick=", GetTickCount());
#endif
#ifdef I30_UI_CONFIG_EXPERIMENT
        if (!video->ui_config_requested && !send_ui_config_request(wire, video))
            return 0;
#endif
        return 1;
    case STOP:
#if defined(OASIS_LATE71) && defined(OASIS_SPLIT70)
        o50(102,3,video->worker.pending,video->worker.pending ? video->worker.code : 0);
#endif
        stop_video(video);
        return 1;
    case FOCUS: {
        if (!(present & 2))
            return 0;
#ifdef I30_RETURN15_TRIAL
        video->return15 = R15_NONE;
#endif
#ifdef I30_TRACE16
        OutputDebugStringW(two == PROJECTED ? L"OASIS16 FOCUS projected\r\n" :
                           L"OASIS16 FOCUS other\r\n");
#endif
        video->stock_focus_pending = 0;
        video->requested_focus = (two == PROJECTED || two == PROJECTED_NO_INPUT) ? two : NATIVE;
        return update_focus(wire, video, 0);
    }
    default:
        return 0;
    }
}

int i30_projection_video(const I30SecureChannel *wire, CE_HANDLE window, int input,
                         int playback, int microphone, int usb_audio, int stock_focus, struct I30FieldDiag *diag)
{
    Projection video = { .wire = wire, .window = window, .state = ADVERTISED, .granted_focus = NATIVE,
                         .stock_focus_pending = stock_focus, .input = input, .last_tick = GetTickCount() };
    int graceful = 0;
    unsigned exit_reason = 0;
#ifdef I30_RUNTIME_ACCELERATION
#ifdef OASIS_PC_SW88
#if defined(I30_DEVICE_BUILD) || !defined(OASIS_OPEN87) || !defined(OASIS_FUSION58)
#error PC software integration requires open87
#endif
    video.acceleration = I30_ACCEL_DDRAW;
    video.alternate58 = 0;
#elif defined(OASIS_DEV47)
    video.acceleration = I30_ACCEL_SOFTWARE;
#else
    video.acceleration = i30_acceleration_preference();
#ifdef OASIS_FUSION58
    video.alternate58 = (video.acceleration == I30_ACCEL_DSP || video.acceleration == I30_ACCEL_DDRAW)
        && GetFileAttributesW(L"\\DiskA\\Application\\NAVI\\Swap58.PC") != UINT32_MAX;
#endif
#endif
#endif
#ifdef I30_CE_WAVE_NATIVE
    video.playback = playback;
#if defined(OASIS_EXTERNAL91) || defined(OASIS_PC_SPLIT190)
    /* The guidance channel uses the same foreground lease, preemption,
     * WaveOut checks and cleanup as the full USB path. */
#ifdef OASIS_CLOSED117
#if defined(I30_DEVICE_BUILD) || !defined(OASIS_PC_SW88) || !defined(OASIS_RETIRE100)
#error Closed guidance route only
#endif
    extern int i30_external_only117(int usb);
    if (!i30_external_only117(usb_audio)) return 0;
#endif
    video.external91 = !usb_audio;
    video.usb_audio = playback;
#else
    video.usb_audio = usb_audio;
#endif
#else
    (void)playback;
    (void)usb_audio;
#endif
#ifdef I30_CE_WAVE_CAPTURE
    video.microphone = microphone;
#else
    (void)microphone;
#endif
#ifdef I30_FIELD_DIAGNOSTICS
    video.diag = diag;
    i30_field_begin_samples(diag);
#ifdef I30_RUNTIME_ACCELERATION
    i30_field_event(diag, "video_mode", (unsigned)video.acceleration, 0);
#endif
#else
    (void)diag;
#endif
#ifdef OASIS_GRACE19
    video.local_exit = CreateEventW(0,1,0,I30_AA_LOCAL_EXIT);
    if (video.local_exit && GetLastError() == 183U) {
        CloseHandle(video.local_exit);
        video.local_exit = 0;
    }
#endif
#ifdef OASIS_OBSERVE_WAVE170
    begin_route165(&video);
#elif defined(OASIS_STATUS61)
    video.link61 = publish61(L"OASIS.61.Service");
#ifdef OASIS_ROUTE77
    if (video.link61) video.monitor77 = publish61(L"OASIS.77.Monitor");
#ifdef OASIS_ROUTE96_PUBLISH
    if (video.monitor77) {
#ifdef OASIS_EXTERNAL91
        const CE_WCHAR *name=music_path96(playback,usb_audio,video.external91);
#else
        const CE_WCHAR *name=music_path96(playback,usb_audio,0);
#endif
        if (name) video.route96=publish61(name);
    }
#endif
#endif
#endif
    video.video_stopped = CreateEventW(0, 1, 0, I30_AA_VIDEO_STOPPED);
#if I30_AA_DIAGNOSTICS
    OutputDebugStringW(L"I30_AA_DIAG event=projection_receive_loop_started\r\n");
    debug_number(L"I30_AA_DIAG guest_tick=", GetTickCount());
#endif
    /* Staged data and immediately completed USB reads skip the wait callback.
     * Service capture and sensors between messages even under continuous video. */
    while (
#ifdef OASIS_WORK65
           (video.aac65 && video.aac65->pending
#ifdef OASIS_REFILL66
            && video.shared_audio && video.shared_audio->pending[0]<2
#endif
           ) ||
#endif
           poll_projection(&video)) {
#ifdef I30_FIELD_DIAGNOSTICS
        i30_field_sample(video.diag, video.diag_presented, 0);
#endif
        unsigned channel, flags, code;
        uint8_t *message;
        I30ReadPoll poll = video.requested_focus || video.stock_focus_pending ? poll_projection :
                           (video.input_bound ? poll_touch : 0);
#ifdef I30_CE_WAVE_NATIVE
        if (video.audio_focused)
            poll = poll_projection;
#endif
#ifdef I30_PROJECTION_NIGHT_SENSOR
        if (video.sensor_subscribed)
            poll = poll_projection;
#endif
#ifdef I30_CE_WAVE_CAPTURE
        if (video.mic_active)
            poll = poll_projection;
#endif
#ifdef I30_VIDEO_WORKER
        if (video.worker.pending)
            poll = poll_projection;
#endif
#ifdef OASIS_GRACE19
        if (!poll && video.local_exit)
            poll = poll_touch;
#endif
#ifdef OASIS_PUMP65
        if (video.aac65 && video.aac65->pending) poll = wait_in65;
#elif defined(OASIS_WORK65)
        if (video.aac65 && video.aac65->pending) poll = poll_projection;
#endif
        I30_STAGE_BEGIN(receive_tick, video.diag);
        int size = wire->receive(wire->context, &channel, &flags, &message, poll, &video);
        I30_STAGE_END(receive_tick, video.diag, receive_ms);
        I30_FIELD_COUNT(video.diag, stages.messages, size > 0);
        if (size < 2) {
            OutputDebugStringW(L"i30 CE projection could not receive a protected AAP message.\r\n");
            exit_reason = 1U;
            break;
        }
#ifdef OASIS_WORK65
#ifdef OASIS_PUBLISH66
        /* Even if a borrowed-body callback published the result, run the
         * ownership, mixer and credit barrier before dispatching STOP. */
        if (poll==wait_in65 && !poll_projection(&video)) {
#else
        if (video.aac65 && video.aac65->pending && !poll_projection(&video)) {
#endif
            exit_reason = 8U;
            break;
        }
#endif
        code = ((unsigned)message[0] << 8) | message[1];
#if I30_AA_DIAGNOSTICS
        report_projection_message(&video, channel, flags, code, (unsigned)size);
#endif
#ifdef OASIS_GRACE19
        if (video.goodbye_sent && channel == 0 && !flags && code == 16 && size == 2) {
            graceful = 1;
            exit_reason = 12U;
            OutputDebugStringW(L"OASIS authenticated GOODBYE reply.\r\n");
            retire_local_listener(&video);
            break;
        }
        if (video.goodbye_sent && !(channel == 0 && !flags && code == GOODBYE))
            continue; /* No new work or ACK after explicit session termination. */
#endif
        if (channel == 0 && !flags) {
            if (code == GOODBYE) {
                const uint8_t reply[] = {0, 16};
                graceful = reset_pointer(&video) && wire->send(wire->context, 0, 0, reply, sizeof(reply));
#ifdef OASIS_GRACE19
                /* Both ends can request shutdown at once. After replying,
                   the locally closing listener still needs retirement. */
                if (graceful && video.goodbye_sent)
                    retire_local_listener(&video);
#endif
                exit_reason = graceful ? 2U : 3U;
                break;
            }
            if (code == PING) {
                message[1] = 12;
                if (!wire->send(wire->context, 0, 0, message, (unsigned)size)) {
                    exit_reason = 4U;
                    break;
                }
#ifdef OASIS_MEDIA_REJOIN
            } else if (code == 12U) {
#ifdef OASIS_IDLE62
                if(echo62(&video.quiet,message,(unsigned)size)){
                    OutputDebugStringW(L"O62 quiet echo\r\n");
                    continue;
                }
#endif
                media_echo(&video, message, (unsigned)size);
#endif
            } else if (code == AUDIO_FOCUS_REQUEST) {
#ifdef I30_CE_WAVE_NATIVE
                if (!audio_focus(&video, message, (unsigned)size)) {
#else
                /* This service advertises only video. Leave the stock audio source in control. */
                const uint8_t reply[] = {0, 19, 8, 3, 16, 0};
                if (!wire->send(wire->context, 0, 0, reply, sizeof(reply))) {
#endif
                    exit_reason = 5U;
                    break;
                }
#ifdef I30_CE_WAVE_CAPTURE
            } else if (code == 17U) { /* VoiceSessionNotification. */
                uint32_t status = 0, unused = 0;
                if (fields(message + 2, (unsigned)size - 2U, &status, &unused) > 0 && status == 2U)
                    stop_microphone(&video);
#endif
            }
            continue;
        }
        if (channel == INPUT_CHANNEL && video.input) {
            if (!input_message(&video, flags, code, message, (unsigned)size)) {
                report_rejected_message(channel, flags, code);
                exit_reason = 6U;
                break;
            }
            continue;
        }
#ifdef I30_PROJECTION_NIGHT_SENSOR
        if (channel == SENSOR_CHANNEL) {
            if (!sensor_message(&video, flags, code, message, (unsigned)size)) {
                report_rejected_message(channel, flags, code);
                exit_reason = 9U;
                break;
            }
            continue;
        }
#endif
#ifdef I30_CE_WAVE_NATIVE
#if defined(OASIS_GUIDE60) || defined(OASIS_EXTERNAL91) || defined(OASIS_PC_SPLIT190)
        if (channel == I30_PROJECTION_AUDIO_CHANNEL
#if defined(OASIS_EXTERNAL91) || defined(OASIS_PC_SPLIT190)
            && video.external91
#endif
            ) {
            report_rejected_message(channel, flags, code);
            exit_reason = 10U;
            break;
        }
#endif
        if (O50_MEDIA_CODEC && channel == I30_PROJECTION_AUDIO_CHANNEL && video.playback) {
            if (!audio_message(&video, flags, code, message, (unsigned)size)) {
                report_rejected_message(channel, flags, code);
                exit_reason = 10U;
                break;
            }
            continue;
        }
#endif
#ifdef I30_SHARED_AUDIO
        if (channel == I30_PROJECTION_GUIDANCE_CHANNEL && video.playback && video.usb_audio) {
#ifdef OASIS_FLOW94
            if (!room94(&video,flags,code,message,(unsigned)size,poll_projection)) {
                exit_reason = 13U;
                break;
            }
#endif
            if (!guidance_message(&video, flags, code, message, (unsigned)size)) {
                report_rejected_message(channel, flags, code);
#ifdef OASIS_PROMPT92
                if (video.external91) {
                    CE_WCHAR status92[] = L"O92 guide 0.\r\n";
                    status92[10] = L'0' + prompt_status92(&video, flags, code, (unsigned)size);
#ifdef OASIS_READY95
                    if (status92[10]==L'6') {
                        /* A single class at terminal rejection. No payload,
                         * lengths, device names or per-packet tracing. */
                        CE_WCHAR pressure[] = L"O95 room X.\r\n";
                        pressure[9] = pressure95(&video);
                        OutputDebugStringW(pressure);
                    }
#endif
                    OutputDebugStringW(status92);
                }
#endif
#ifdef OASIS_RETIRE100
                if (retire_pressure100(&video,flags,code,message,(unsigned)size))
                    continue; /* Audio failed. Keep servicing unrelated channels. */
#endif
                exit_reason = 13U; /* Guidance trial rejection, not GOODBYE. */
                break;
            }
            continue;
        }
#endif
#ifdef I30_CE_WAVE_CAPTURE
        if (channel == I30_PROJECTION_MIC_CHANNEL && video.microphone) {
            if (!microphone_message(&video, flags, code, message, (unsigned)size)) {
                report_rejected_message(channel, flags, code);
                exit_reason = 11U;
                break;
            }
            continue;
        }
#endif
        if (channel != VIDEO_CHANNEL ||
            !(flags == CONTROL ? control(wire, &video, code, message, (unsigned)size) :
              !flags && media(wire, &video, code, message, (unsigned)size))) {
            report_rejected_message(channel, flags, code);
            exit_reason = 7U;
            break;
        }
    }
#ifdef OASIS_WORK65
    join65(video.aac65);
    video.aac65 = 0;
#endif
    if (!exit_reason)
        exit_reason = 8U; /* Focus/touch poll stopped before a peer message was handled. */
    FIELD_EVENT(&video, "projection_exit", exit_reason, graceful);
#ifdef OASIS_WHY92
#if defined(I30_DEVICE_BUILD) || !defined(OASIS_EXTERNAL91) || !defined(OASIS_PC_SW88)
#error Only the PC external-audio desktop may report this exit
#endif
    /* One bounded, non-identifying category at shutdown. Do not print any
     * channel contents, device or user data. Keep O61 cleanup separate. */
    CE_WCHAR why92[] = L"O92 end 0.\r\n";
    if (exit_reason && exit_reason <= 13U)
        why92[8] = L"0123456789ABCDEF"[exit_reason];
    OutputDebugStringW(why92);
#endif
#if I30_AA_DIAGNOSTICS
    OutputDebugStringW(L"I30_AA_DIAG event=projection_receive_loop_exit\r\n");
    debug_number(L"I30_AA_DIAG guest_tick=", GetTickCount());
    debug_number(L"I30_AA_DIAG exit_reason=", exit_reason);
    debug_number(L"I30_AA_DIAG rendered_packets=", video.frames_presented);
#endif
    if (video.touch_enabled) {
        uint32_t result;
        touch_window(&video, I30_TOUCH_DISABLE, &result);
    }
    reset_video(&video);
#ifdef OASIS_GRACE19
    if (video.local_exit)
        CloseHandle(video.local_exit);
#endif
#ifdef OASIS_CLAIM56
    if (video.stop_claim) CloseHandle(video.stop_claim);
#endif
#ifdef OASIS_OBSERVE_WAVE170
    clear61(&video.mode61);
    retire_monitor77(&video);
#elif defined(OASIS_STATUS61)
    clear61(&video.mode61);
#ifdef OASIS_ROUTE77
    retire_monitor77(&video);
    clear61(&video.wave77);
#endif
    clear61(&video.link61);
    OutputDebugStringW(L"O61 release\r\n");
#endif
    if (video.video_stopped)
        CloseHandle(video.video_stopped);
#ifdef I30_CE_WAVE_NATIVE
    release_audio(&video);
#ifdef OASIS_LC50
    lc50_stop(&video.lc);
    if (video.lc.lib) o50(10,4,1,FreeLibrary(video.lc.lib));
#endif
#ifdef I30_SHARED_AUDIO
    if (video.shared_audio)
        LocalFree(video.shared_audio);
#endif
    if (video.usb_audio)
        i30_wave_retry_pending();
#ifdef OASIS_OBSERVE_WAVE170
    clear61(&video.wave77);
    clear61(&video.link61);
#endif
#endif
#ifdef I30_FIELD_DIAGNOSTICS
    i30_field_sample(video.diag, video.diag_presented, 1);
    FIELD_EVENT(&video, "projection_cleanup", video.diag_presented, video.granted_focus);
#endif
    return graceful;
}
