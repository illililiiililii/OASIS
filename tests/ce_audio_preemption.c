/* Compile the production focus and PCM handlers against an isolated LCD and wave lease. */
#define I30_CE_WAVE_NATIVE 1
#define I30_CE_WAVE_CAPTURE 1
#define I30_VIRTUAL_LCD_BENCH 1
#include "../src/ce/ce_aa_projection.c"

#ifdef I30_FIELD_DIAGNOSTICS
static I30FieldDiag counters = {.file = (CE_HANDLE)1};
#ifdef I30_GUIDANCE_TRIAL
static uint32_t trial_exit_reason, trial_exit_graceful;
#endif
void i30_field_begin_samples(I30FieldDiag *diag) { (void)diag; }
void i30_field_event(I30FieldDiag *diag, const char *event, uint32_t a, uint32_t b)
{
#ifdef I30_GUIDANCE_TRIAL
    const char *p = event, *expected = "projection_exit";
    while (*p && *expected && *p == *expected) { ++p; ++expected; }
    if (!*p && !*expected) {
        trial_exit_reason = a; trial_exit_graceful = b;
    }
#endif
    (void)diag; (void)event; (void)a; (void)b;
}
void i30_field_sample(I30FieldDiag *diag, uint32_t pictures, int final)
{
    (void)diag; (void)pictures; (void)final;
}
void i30_video_measure(I30Video *video, I30FieldDiag *diag) { (void)video; (void)diag; }
uint32_t i30_field_decode_start(const I30FieldDiag *diag) { (void)diag; return 0; }
#endif

static I30Playback device;
static int deny_acquire, deny_capture, fail_wave_release;
static Projection *preempt_acquire, *preempt_capture, *preempt_read;
#ifdef INTERRUPT_COPY183
static Projection *interrupt183;
#endif
static unsigned mic_frames, mic_reads, mic_closes;
static int empty_read;
static I30Capture capture;
static unsigned mic_responses, mic_last_ok;
static uint32_t now = 500;
uint32_t GetTickCount(void) { return now; }
int32_t SendMessageTimeout(CE_HANDLE window, unsigned message, uint32_t request, int32_t data,
                           unsigned flags, unsigned timeout, uint32_t *result)
{
    (void)window; (void)message; (void)request; (void)data;
    (void)flags; (void)timeout; (void)result;
    return 0;
}
static unsigned capture_attempts;
I30Capture *i30_capture_acquire(void)
{
    ++capture_attempts;
    if (preempt_capture)
        preempt_capture->window = (CE_HANDLE)2;
    return deny_capture ? 0 : &capture;
}
MMRESULT i30_capture_release(I30Capture *in)
{
    if (in != &capture)
        return MMSYSERR_INVALHANDLE;
    ++mic_closes;
    return fail_wave_release ? WAVERR_STILLPLAYING : MMSYSERR_NOERROR;
}
MMRESULT i30_capture_read(I30Capture *in, BYTE *pcm, DWORD capacity, DWORD *size)
{
    if (in != &capture || capacity != I30_CAPTURE_BYTES)
        return MMSYSERR_INVALPARAM;
    ++mic_reads;
    if (preempt_read)
        preempt_read->window = (CE_HANDLE)2;
    pcm[0] = 67;
    *size = empty_read ? 0 : capacity;
    return MMSYSERR_NOERROR;
}
static unsigned acquires, releases, writes, losses, gains, acks, stock_focus_replies, video_gains;
static unsigned video_stops, decoder_closes;
static Projection session;
static unsigned wave_retries;

void i30_wave_retry_pending(void) { ++wave_retries; }
#ifdef OASIS_GRACE19
enum ExitCase { PEER_GOODBYE, LOCAL_ACK, CROSSED_GOODBYE, CROSSED_SEND_FAILURE, LOCAL_TIMEOUT };
enum GateCase { EXISTING_GATE, NEW_GATE, CREATE_GATE_FAILED, SIGNAL_GATE_FAILED };
static enum ExitCase exit_case;
static enum GateCase gate_case;
static unsigned sent_goodbye, sent_reply, opened_gate, signaled_gate, closed_gate, closed_local;
static uint32_t last_error;
#endif
static const BYTE *last_pcm;
static unsigned pcm_head, pcm_tail;
static uint8_t scratch[I30_PLAYBACK_BYTES];
static unsigned busy_writes;
static uint8_t held[0x4000 + I30_PLAYBACK_BYTES];
static unsigned held_frees, scratch_frees, pcm_allocations, last_allocation;

#ifdef I30_GUIDANCE_TRIAL
static I30TrialChannels shared_audio_storage;
static unsigned shared_audio_allocated, playback_attempts, bad_pcm;
static const unsigned *expected_pcm;
static unsigned expected_pcm_count, short_pcm_index = (unsigned)-1;
#endif
void *LocalAlloc(uint32_t flags, uint32_t bytes)
{
    (void)flags;
#ifdef I30_GUIDANCE_TRIAL
    if (bytes == sizeof(shared_audio_storage) && !shared_audio_allocated) {
        shared_audio_allocated = 1;
        return &shared_audio_storage;
    }
#endif
    if (bytes < sizeof(scratch) || bytes > sizeof(held)) return 0;
    ++pcm_allocations;
    last_allocation = bytes;
    return bytes == sizeof(scratch) ? scratch : held;
}
void *LocalFree(void *buffer)
{
    if (buffer == scratch) ++scratch_frees;
    if (buffer == held)
        ++held_frees;
#ifdef I30_GUIDANCE_TRIAL
    if (buffer == &shared_audio_storage)
        shared_audio_allocated = 0;
#endif
    return 0;
}

void OutputDebugStringW(const CE_WCHAR *text) { (void)text; }
void i30_video_close(I30Video *decoder) { if (decoder) ++decoder_closes; }
int EventModify(CE_HANDLE event, uint32_t action)
{
#ifdef OASIS_GRACE19
    if (event == (CE_HANDLE)4 && action == 3U) {
        ++signaled_gate;
        return gate_case != SIGNAL_GATE_FAILED;
    }
#endif
    if (event == session.video_stopped && action == 3U)
        ++video_stops;
    return 1;
}
I30Playback *i30_playback_acquire(void)
{
    ++acquires;
    if (preempt_acquire)
        preempt_acquire->window = (CE_HANDLE)2;
    return deny_acquire ? 0 : &device;
}
MMRESULT i30_playback_release(I30Playback *out)
{
    if (out != &device)
        return MMSYSERR_INVALHANDLE;
    ++releases;
    return fail_wave_release ? WAVERR_STILLPLAYING : MMSYSERR_NOERROR;
}
#ifdef OASIS_TEST_SLOTS93
/* Deterministic serial WaveOut consumer. Never release a submitted buffer
 * until every preceding 20ms block and this block have been consumed. */
static uint32_t free93[I30_PLAYBACK_SLOTS],end93,busy93;
#ifdef TRACE_BUSY96
static Projection *poll_owner96;
#endif
#endif
MMRESULT i30_playback_write(I30Playback *out, const BYTE *pcm, DWORD size)
{
    (void)out;
#ifdef I30_GUIDANCE_TRIAL
    ++playback_attempts;
#endif
#ifdef INTERRUPT_COPY183
    if (interrupt183) {
        Projection *owner=interrupt183;
        interrupt183=0;
        if (!out->can_submit || out->submit_context!=owner ||
            !owner->shared_audio->audio.output_in_progress || !owner->shared_audio->audio.queue.active)
            ++bad_pcm;
        owner->window=(CE_HANDLE)2;
        if (out->can_submit && out->can_submit(owner)) ++bad_pcm;
        return MMSYSERR_ALLOCATED;
    }
#endif
    if (busy_writes) {
        --busy_writes;
        return WAVERR_STILLPLAYING;
    }
#ifdef I30_GUIDANCE_TRIAL
#ifdef OASIS_TEST_SLOTS93
    if (out!=&device || out->cursor>=I30_PLAYBACK_SLOTS) return MMSYSERR_INVALHANDLE;
    if (free93[out->cursor]>now) {
#ifdef TRACE_BUSY96
        if (!busy93) {
            const Projection *v=poll_owner96;
            const I30TrialChannels *c=v->shared_audio;
            volatile uint32_t *r=(volatile uint32_t *)0x10a200;
            r[0]=now; r[1]=free93[out->cursor]; r[2]=writes; r[3]=out->cursor;
            r[4]=out->slots[out->cursor].dwFlags; r[5]=c->pending[1];
            r[6]=c->audio.queue.used[1]; r[7]=v->shared_audio_time;
            r[8]=v->shared_audio_due; r[9]=v->busy_deadline;
            r[10]=v->waiting_header95!=NULL; r[11]=v->priming95;
        }
#endif
        ++busy93;
        return WAVERR_STILLPLAYING;
    }
    if (now>end93) end93=now;
    end93+=20;
#ifdef HOLD95
    /* One serial completion is late. All later headers remain behind it.
     * No synthetic write refusal. Enforce real occupancy on every retry. */
#if !defined(OASIS_FLOW_FIXTURE94) || !defined(WAVE95) || defined(REJECT94) || defined(PRIOR95)
#error Delayed completion requires the isolated serial guidance fixture
#endif
    if (writes==10U) end93+=HOLD95;
#endif
    free93[out->cursor]=end93;
#ifdef WAVE95
    out->slots[out->cursor].dwFlags=WHDR_PREPARED|WHDR_INQUEUE;
#endif
    out->cursor=(out->cursor+1U)%I30_PLAYBACK_SLOTS;
#endif
#ifdef OASIS_CHECK_PROMPT92
    if (size != 3840 || out != &device) ++bad_pcm;
    else for (unsigned i=8;i<size;i+=12) {
        unsigned input=(writes*320U+i/12U)&16383U;
#ifdef FRESH100
        /* A distinct new prompt must not replay the old rejected mixer head. */
        if (fresh_ramp100) input=10000U+2000U*fresh_ramp100+i/12U;
#endif
        for (unsigned j=i;j<i+4;j+=2)
            if (((unsigned)pcm[j]|((unsigned)pcm[j+1]<<8))!=input) ++bad_pcm;
    }
#endif
#ifdef OASIS_CHECK_CADENCE51
    if (size != 3840) ++bad_pcm;
    else for (unsigned i=0;i<size;i+=2) {
        unsigned absolute=writes*1920U+i/2U;
        unsigned sample=(unsigned)pcm[i]|((unsigned)pcm[i+1]<<8);
        if (sample!=(absolute&16383U)) ++bad_pcm;
    }
#endif
    if (expected_pcm) {
        if (out != &device || size != I30_PLAYBACK_BYTES || writes >= expected_pcm_count)
            ++bad_pcm;
        else
            for (unsigned i = 0; i < size; i += 2) {
                const unsigned sample = pcm[i] | ((unsigned)pcm[i + 1] << 8);
                const unsigned expected = writes == short_pcm_index && i >= 12U ? 0 : expected_pcm[writes];
                if (sample != expected)
                    ++bad_pcm;
            }
    }
#endif
    last_pcm = pcm;
    pcm_head = pcm[0];
    pcm_tail = pcm[size - 1];
    ++writes;
    return MMSYSERR_NOERROR;
}
CE_HANDLE CreateEventW(void *security, int manual, int initial, const CE_WCHAR *name)
{
    (void)security; (void)manual; (void)initial; (void)name;
#ifdef OASIS_GRACE19
    const CE_WCHAR *suffix = L"I30AA.GD13MY.061.USB.";
    while (*suffix && *name == *suffix) {
        ++name;
        ++suffix;
    }
    if (!*suffix && *name == L'L') {
        last_error = 0;
        return (CE_HANDLE)3;
    }
    if (!*suffix && *name == L'G') {
        ++opened_gate;
        if (gate_case == CREATE_GATE_FAILED)
            return 0;
        last_error = gate_case == NEW_GATE ? 0 : 183U;
        return (CE_HANDLE)4;
    }
#endif
    return 0;
}
#ifdef OASIS_GRACE19
uint32_t GetLastError(void) { return last_error; }
uint32_t WaitForSingleObject(CE_HANDLE handle, uint32_t timeout)
{
    return handle == (CE_HANDLE)3 && !timeout && exit_case != PEER_GOODBYE ? 0U : 258U;
}
#endif
int CloseHandle(CE_HANDLE handle)
{
#ifdef OASIS_GRACE19
    if (handle == (CE_HANDLE)4)
        ++closed_gate;
    if (handle == (CE_HANDLE)3)
        ++closed_local;
#else
    (void)handle;
#endif
    return 1;
}
CE_HANDLE GetDC(CE_HANDLE window) { (void)window; return 0; }
int ReleaseDC(CE_HANDLE window, CE_HANDLE dc) { (void)window; (void)dc; return 1; }
#ifdef I30_RETURN15_CASES
I30Video *i30_video_open(void) { return (I30Video *)1; }
#else
I30Video *i30_video_open(void) { return 0; }
#endif
int i30_video_push(I30Video *video, const I30VideoTarget *target, uint8_t *bytes, unsigned size)
{
#ifdef VIDEO101
    static unsigned expected101=1;
#ifdef EXHAUST011
    const unsigned count101=15; /* Two more markers per new peer request. */
#else
    const unsigned count101=5;
#endif
#ifdef DEPTH140
    if (expected101==1) {
        static const uint8_t headers[]={0,0,1,0x67,0x80,0,0,1,0x68,0x80,0,0,1,0x65};
        if (!bytes || size!=sizeof(headers)+1) return -1;
        for (unsigned j=0;j<sizeof(headers);++j) if(bytes[j]!=headers[j]) return -1;
        bytes+=sizeof(headers);
        size-=sizeof(headers);
    }
#endif
    if (video!=(I30Video *)1 || !target || !bytes || size!=1 ||
        bytes[0]!=expected101 || expected101>count101) return -1;
    ++expected101;
#else
    (void)video; (void)bytes; (void)size;
#endif
    return target != 0;
}

static int immediate_receive(void *context, unsigned *channel, unsigned *flags, uint8_t **message,
                             I30ReadPoll poll, void *poll_context)
{
    static uint8_t notification[] = {0, 17, 8, 1};
    static uint8_t goodbye[] = {0, 15};
    static unsigned count;
    (void)context; (void)poll; /* The USB transfer already completed. */
    *channel = *flags = 0;
    if (!count++) {
        Projection *video = poll_context;
        video->state = STREAMING;
        video->granted_focus = PROJECTED;
        video->rendered = video->mic_frame_ready = 1;
        video->mic_active = 1;
        video->mic_input = &capture;
        video->mic_state = CONFIGURED;
        *message = notification;
        return sizeof(notification);
    }
    *message = goodbye;
    return sizeof(goodbye);
}

static int record(void *context, unsigned channel, unsigned flags, const uint8_t *data, unsigned size)
{
    (void)context;
    if (channel == I30_PROJECTION_MIC_CHANNEL && flags == CONTROL &&
        size == 4 && data[1] == 8 && data[3] == 0)
        return 1;
    if (flags)
        return 0;
    if (channel == VIDEO_CHANNEL && size == 6 && data[1] == 4)
        return 1;
    if (channel == I30_PROJECTION_MIC_CHANNEL && size == 9 && data[1] == 3)
        return 1;
    if (channel == I30_PROJECTION_MIC_CHANNEL && size >= 4 && data[1] == 6) {
        ++mic_responses;
        mic_last_ok = data[3] == 0;
        return 1;
    }
    if (!channel && size == 2 && data[1] == 16)
        return 1;
    if (channel == I30_PROJECTION_AUDIO_CHANNEL && size == 6 && data[1] == 4)
        ++acks;
    else if (channel == I30_PROJECTION_MIC_CHANNEL && size == 10 + I30_CAPTURE_BYTES && data[10] == 67)
        ++mic_frames;
    else if (!channel && size == 6 && data[1] == 19 && data[3] == 3 && data[5] == 1)
        ++losses;
    else if (!channel && size == 6 && data[1] == 19 && data[3] == 6 && data[5] == 0)
        ++gains;
    else if (!channel && size == 6 && data[1] == 19 && data[3] == 3 && data[5] == 0)
        ++stock_focus_replies;
    else if (channel == VIDEO_CHANNEL && size == 6 && data[1] == 8 && data[3] == PROJECTED && data[5] == 1)
        ++video_gains;
    else
        return 0;
    return 1;
}

static int reject_stock_focus(void *context, unsigned channel, unsigned flags, const uint8_t *data, unsigned size)
{
    unsigned *attempts = context;
    if (channel == VIDEO_CHANNEL && !flags && size == 6 && data[1] == 8 && data[3] == NATIVE)
        ++*attempts;
    return 0;
}

#ifdef OASIS_GRACE19
static int receive_exit(void *context, unsigned *channel, unsigned *flags, uint8_t **message,
                        I30ReadPoll poll, void *poll_context)
{
    static uint8_t goodbye[] = {0, GOODBYE, 8, 1};
    static uint8_t reply[] = {0, 16};
    (void)context; (void)poll; (void)poll_context;
    *channel = *flags = 0;
    *message = exit_case == LOCAL_ACK ? reply : goodbye;
    return exit_case == LOCAL_ACK ? sizeof(reply) : sizeof(goodbye);
}

static int send_exit(void *context, unsigned channel, unsigned flags, const uint8_t *data, unsigned size)
{
    (void)context;
    if (channel || flags)
        return 0;
    if (size == 4 && data[0] == 0 && data[1] == GOODBYE && data[2] == 8 && data[3] == 1) {
        ++sent_goodbye;
        return 1;
    }
    if (size == 2 && data[0] == 0 && data[1] == 16) {
        ++sent_reply;
        return exit_case != CROSSED_SEND_FAILURE;
    }
    return 0;
}

typedef struct LocalExitAudioTest {
    unsigned previous_releases, previous_mic_closes;
    unsigned calls, channel;
    int audio_returned;
} LocalExitAudioTest;

static int fail_exit_send(void *context, unsigned channel, unsigned flags, const uint8_t *data, unsigned size)
{
    LocalExitAudioTest *test = context;
    (void)flags; (void)data; (void)size;
    ++test->calls;
    test->channel = channel;
    test->audio_returned = releases == test->previous_releases + 1 &&
                           mic_closes == test->previous_mic_closes + 1;
    return 0;
}

static int exercise_local_exit_audio(void)
{
    for (unsigned pointer_down = 0; pointer_down <= 1; ++pointer_down) {
        LocalExitAudioTest test = { .previous_releases = releases, .previous_mic_closes = mic_closes };
        const I30SecureChannel wire = { .context = &test, .send = fail_exit_send };
        Projection closing = { .wire = &wire, .pointer_down = pointer_down, .audio_focused = 1,
                               .audio_output = &device, .mic_active = 1, .mic_input = &capture };
        if (send_local_exit(&closing) || closing.goodbye_sent || test.calls != 1 ||
            test.channel != (pointer_down ? INPUT_CHANNEL : 0) || !test.audio_returned ||
            closing.audio_output || closing.audio_focused || closing.mic_input || closing.mic_active)
            return 140 + pointer_down;
    }
    return 0;
}

#ifdef I30_PCM_BACKPRESSURE
typedef struct ExitWithPcm {
    enum ExitCase ending;
    unsigned reads, credits;
    int timeout_boundary_ok;
} ExitWithPcm;

static int receive_exit_with_pcm(void *context, unsigned *channel, unsigned *flags, uint8_t **message,
                                 I30ReadPoll poll, void *poll_context)
{
    static uint8_t pcm[10 + I30_PLAYBACK_BYTES];
    ExitWithPcm *test = context;
    if (!test->reads++) {
        Projection *video = poll_context;
        video->audio_state = STREAMING;
        video->audio_session = 9;
        video->audio_focused = 1;
        video->audio_output = &device;
        exit_case = test->ending;
        *channel = I30_PROJECTION_AUDIO_CHANNEL;
        *flags = 0;
        *message = pcm;
        return sizeof(pcm);
    }
    if (exit_case == LOCAL_TIMEOUT) {
        now += 499;
        int still_waiting = poll && poll(poll_context);
        ++now;
        test->timeout_boundary_ok = still_waiting && !poll(poll_context);
        return 0;
    }
    return receive_exit(context, channel, flags, message, poll, poll_context);
}

static int send_exit_with_pcm(void *context, unsigned channel, unsigned flags, const uint8_t *data, unsigned size)
{
    ExitWithPcm *test = context;
    if (channel == I30_PROJECTION_AUDIO_CHANNEL && !flags && size >= 2 && data[0] == 0x80 && data[1] == 4) {
        ++test->credits;
        return 1;
    }
    return send_exit(context, channel, flags, data, size);
}

static int exercise_exit_with_pcm(void)
{
    for (enum ExitCase ending = LOCAL_ACK; ending <= LOCAL_TIMEOUT; ++ending) {
        ExitWithPcm test = { .ending = ending };
        const I30SecureChannel wire = {
            .context = &test, .send = send_exit_with_pcm, .receive = receive_exit_with_pcm
        };
        const unsigned before_frees = scratch_frees, before_large = held_frees, before_releases = releases;
        const int graceful = ending == LOCAL_ACK || ending == CROSSED_GOODBYE;
        exit_case = PEER_GOODBYE;
        gate_case = EXISTING_GATE;
        sent_goodbye = sent_reply = opened_gate = signaled_gate = closed_gate = closed_local = 0;
        busy_writes = 1;
        if (i30_projection_video(&wire, (CE_HANDLE)1, 0, 1, 0, 1, 0, NULL) != graceful ||
            busy_writes || scratch_frees != before_frees + 1 || held_frees != before_large ||
            last_allocation != I30_PLAYBACK_BYTES || releases != before_releases + 1 ||
            sent_goodbye != 1 || sent_reply != (unsigned)(ending == CROSSED_GOODBYE || ending == CROSSED_SEND_FAILURE) ||
            signaled_gate != (unsigned)graceful || test.reads != 2 || test.credits ||
            test.timeout_boundary_ok != (ending == LOCAL_TIMEOUT))
            return 150 + ending;
    }
    return 0;
}
#endif

static int exercise_exit(void)
{
    static const I30SecureChannel wire = {.send = send_exit, .receive = receive_exit};
    for (exit_case = PEER_GOODBYE; exit_case <= CROSSED_SEND_FAILURE; ++exit_case) {
        const int retire = exit_case == LOCAL_ACK || exit_case == CROSSED_GOODBYE;
        for (gate_case = EXISTING_GATE; gate_case <= SIGNAL_GATE_FAILED; ++gate_case) {
            sent_goodbye = sent_reply = opened_gate = signaled_gate = closed_gate = closed_local = 0;
            int graceful = i30_projection_video(&wire, (CE_HANDLE)1, 0, 0, 0, 0, 0, NULL);
            if (sent_goodbye != (unsigned)(exit_case != PEER_GOODBYE) ||
                sent_reply != (unsigned)(exit_case != LOCAL_ACK) ||
                graceful != (exit_case != CROSSED_SEND_FAILURE) ||
                opened_gate != (unsigned)retire || closed_local != 1 ||
                closed_gate != (unsigned)(retire && gate_case != CREATE_GATE_FAILED) ||
                signaled_gate != (unsigned)(retire && (gate_case == EXISTING_GATE || gate_case == SIGNAL_GATE_FAILED)))
                return 120 + 4 * exit_case + gate_case;
        }
    }
    return exercise_local_exit_audio();
}
#endif

#ifdef I30_RETURN15_CASES
static int focus15_send(void *c, unsigned channel, unsigned flags, const uint8_t *m, unsigned n)
{
    if (channel == VIDEO_CHANNEL && !flags && n == 6 && m[1] == 4)
        return 1;
    if (channel != VIDEO_CHANNEL || flags || n != 6 || m[1] != 8)
        return 0;
    if (m[3] == PROJECTED)
        ++*(unsigned *)c;
    return 1;
}

static int exercise15(void)
{
    unsigned grants = 0;
    const I30SecureChannel wire = {.context=&grants, .send=focus15_send};
    uint8_t start[] = {0x80, START & 255U, 8, 11, 16, 0};
    uint8_t stop[] = {0x80, STOP & 255U};
    uint8_t native[] = {0x80, FOCUS & 255U, 16, NATIVE};
    for (unsigned scenario=0; scenario<10; ++scenario) {
        now = 0xffffff00U; /* Cross the tick wrap even in the accepted cases. */
        Projection v = {.wire=&wire, .window=(CE_HANDLE)1, .state=STREAMING,
            .requested_focus=PROJECTED, .granted_focus=PROJECTED};
        if (scenario != 1) {
            v.window=(CE_HANDLE)2;
            if (!update_focus(&wire,&v,1) || v.granted_focus!=NATIVE) return 101;
            v.window=(CE_HANDLE)1;
            if (!update_focus(&wire,&v,1) || v.granted_focus!=PROJECTED) return 102;
        }
        now += scenario==5 ? 5000U : 3777U;
        v.rendered=1;
        v.video_stopped=(CE_HANDLE)3;
        unsigned before=grants;
        if (!media(&wire,&v,STOP,stop,sizeof(stop)) || v.requested_focus ||
            v.granted_focus!=NATIVE || grants!=before) return 103;
        if (scenario==6) now += 1223U; /* Expire just before START. */
        else if (scenario==7) now += 1222U; /* Still valid at 4999 ms. */
        else now += 104U;
        if (scenario==8 || scenario==9) {
            if (scenario==8) v.window=(CE_HANDLE)2;
            else now += 5000U;
            if (!update_focus(&wire,&v,1)) return 109;
            v.window=(CE_HANDLE)1;
#ifdef I30_RETURN15_TRIAL
            if (scenario==9 && v.return15!=R15_NONE) return 110;
#endif
        }
        if (scenario==2) v.window=(CE_HANDLE)2;
        if (scenario==3 && !media(&wire,&v,FOCUS,native,sizeof(native))) return 104;
        if (scenario==4 && !media(&wire,&v,STOP,stop,sizeof(stop))) return 105;
        if (!media(&wire,&v,START,start,sizeof(start))) return 106;
        int restore=0;
#ifdef I30_RETURN15_TRIAL
        restore=scenario==0 || scenario==7;
#endif
        if ((v.granted_focus==PROJECTED)!=restore || grants!=before+restore) return 107;
        if (!update_focus(&wire,&v,1) || grants!=before+restore) return 108;
#ifdef I30_RETURN15_TRIAL
        uint8_t au[11]={0};
        if (!v.await_restart_picture || !media(&wire,&v,DATA,au,sizeof(au)) ||
            v.await_restart_picture==restore) return 111;
#endif
        reset_video(&v);
    }
    return 0;
}
#endif

int exercise(void)
{
#if defined(OASIS_GRACE19) && defined(I30_PCM_BACKPRESSURE)
    return exercise_exit_with_pcm();
#elif defined(OASIS_GRACE19)
    return exercise_exit();
#endif
#ifdef I30_RETURN15_CASES
    return exercise15();
#endif
    static const I30SecureChannel channel = {.send = record};
    const uint8_t focus[] = {0, 18, 8, 1};
    const uint8_t pcm[14] = {0};
#ifdef I30_FIELD_DIAGNOSTICS
    session.diag = &counters;
#endif
    session.wire = &channel;
    session.window = (CE_HANDLE)1;
    session.state = CONFIGURED;
    session.granted_focus = NATIVE;
    session.stock_focus_pending = 1;
    session.playback = 1;
    if (!audio_focus(&session, focus, sizeof(focus)) || stock_focus_replies != 1 ||
        acquires || session.audio_output || session.audio_focused)
        return 7;
    if (!offer_stock_focus(&session) || session.stock_focus_pending || session.granted_focus != PROJECTED ||
        video_gains != 1 || !offer_stock_focus(&session) || video_gains != 1)
        return 8;
    session.audio_state = STREAMING;
    if (!audio_message(&session, 0, DATA, pcm, sizeof(pcm)) || acks != 1 || writes || session.audio_block)
        return 13;

    session.usb_audio = 1;
    session.audio_state = ADVERTISED;
    session.granted_focus = NATIVE;
    session.requested_focus = 0;
    session.stock_focus_pending = 1;
    if (!offer_stock_focus(&session) || !session.stock_focus_pending || video_gains != 1)
        return 9;
    session.audio_state = STREAMING;
    if (!offer_stock_focus(&session) || session.stock_focus_pending || video_gains != 2)
        return 10;
    if (!audio_focus(&session, focus, sizeof(focus)) || !session.audio_focused)
        return 1;
    if (!audio_message(&session, 0, DATA, pcm, sizeof(pcm)) || session.audio_used != 4)
        return 2;
    session.window = (CE_HANDLE)2; /* The isolated surface still belongs to window 1. */
    if (!audio_message(&session, 0, DATA, pcm, sizeof(pcm)) || session.audio_used ||
        session.audio_output || session.audio_focused || releases != 1 || losses != 1)
        return 3;
    if (!yield_preempted_audio(&session) || releases != 1 || losses != 1)
        return 4;
    session.window = (CE_HANDLE)1;
    if (!audio_message(&session, 0, DATA, pcm, sizeof(pcm)) || session.audio_used || acks != 4)
        return 5;
    if (!audio_focus(&session, focus, sizeof(focus)) || !session.audio_focused || gains != 2 || writes)
        return 6;
    static uint8_t full[10 + I30_PLAYBACK_BYTES];
    full[10] = 42;
    full[sizeof(full) - 1] = 10;
    if (!audio_message(&session, 0, DATA, full, sizeof(full)) || writes != 1 ||
        last_pcm != full + 10 || pcm_head != 42 || pcm_tail != 10 || session.audio_used)
        return 11;
    full[10] = 99;
    full[sizeof(full) - 5] = 71;
    if (!audio_message(&session, 0, DATA, pcm, sizeof(pcm)) ||
        !audio_message(&session, 0, DATA, full, sizeof(full)) || writes != 2 ||
        last_pcm != session.audio_block || pcm_head != 0 || pcm_tail != 71 || session.audio_used != 4)
        return 12;
    const uint8_t stop[] = {0x80, STOP & 255U};
    const uint8_t start[] = {0x80, START & 255U, 8, 11, 16, 0};
    if (!audio_message(&session, 0, STOP, stop, sizeof(stop)) ||
        session.audio_state != CONFIGURED || !session.audio_focused || session.audio_output ||
        session.audio_block || session.audio_used || releases != 2 || losses != 1)
        return 14;
    if (!audio_message(&session, 0, START, start, sizeof(start)) || acquires != 2 ||
        !audio_message(&session, 0, DATA, full, sizeof(full)) ||
        acquires != 3 || writes != 3 || pcm_head != 99 || !session.audio_focused)
        return 15;
    if (!audio_message(&session, 0, STOP, stop, sizeof(stop)) || releases != 3)
        return 16;
    session.window = (CE_HANDLE)2;
    if (!audio_message(&session, 0, START, start, sizeof(start)) ||
        !audio_message(&session, 0, DATA, full, sizeof(full)) ||
        acquires != 3 || releases != 3 || losses != 2 || session.audio_focused)
        return 17;
    /* A phone can stop video during rear-camera preemption. Close the
     * decoder and make the original focus request eligible on return. */
    session.state = STREAMING;
    session.granted_focus = NATIVE;
    session.requested_focus = PROJECTED;
    session.decoder = (I30Video *)1;
    session.rendered = 1;
    session.video_stopped = (CE_HANDLE)3;
    stop_video(&session);
    if (session.state != CONFIGURED || session.requested_focus != PROJECTED ||
        session.granted_focus != NATIVE || session.decoder || video_stops != 1 || decoder_closes != 1)
        return 18;
    const unsigned grants_before = video_gains;
    if (!update_focus(&channel, &session, 1) || video_gains != grants_before)
        return 19;
    session.window = (CE_HANDLE)1;
    if (!update_focus(&channel, &session, 1) || video_gains != grants_before + 1 ||
        session.granted_focus != PROJECTED)
        return 20;
    session.state = STREAMING;
    stop_video(&session);
    if (session.state != CONFIGURED || session.requested_focus ||
        !update_focus(&channel, &session, 1) || video_gains != grants_before + 1)
        return 21;
    /* STOP released the wave handle while retaining the previous focus.
     * Repeating GAIN cannot acknowledge a device that is now busy. */
    if (!audio_focus(&session, focus, sizeof(focus)) ||
        !audio_message(&session, 0, STOP, stop, sizeof(stop)) ||
        session.audio_output || !session.audio_focused)
        return 22;
    deny_acquire = 1;
    if (!audio_focus(&session, focus, sizeof(focus)) || session.audio_focused ||
        session.audio_output || stock_focus_replies != 2)
        return 23;

    /* One unacknowledged frame at most, including continuously readable USB. */
    session.microphone = 1;
    session.state = STREAMING;
    session.granted_focus = PROJECTED;
    session.rendered = session.mic_frame_ready = 1;
    session.mic_active = 1;
    session.mic_input = &capture;
    session.mic_state = CONFIGURED;
    session.mic_session = 3;
    if (!poll_projection(&session) || !poll_projection(&session) ||
        mic_frames != 1 || mic_reads != 1 || !session.mic_pending)
        return 24;
    const uint8_t ack[] = {0x80, 4, 8, 3, 16, 1};
    if (!microphone_message(&session, 0, 0x8004, ack, sizeof(ack)) ||
        !poll_projection(&session) || mic_frames != 2 || mic_reads != 2)
        return 25;
    session.window = (CE_HANDLE)2;
    if (!poll_projection(&session) || mic_reads != 2 || mic_closes != 1 ||
        session.mic_input || session.mic_active || session.mic_pending)
        return 26;
#ifdef I30_FIELD_ACCEL_DETAIL
    if (counters.pcm_received != 4 * I30_PLAYBACK_BYTES + 20 ||
        counters.pcm_queued != 3 * I30_PLAYBACK_BYTES ||
        counters.pcm_unfocused != I30_PLAYBACK_BYTES + 12 || counters.pcm_busy ||
        counters.mic_sent != 2 * I30_CAPTURE_BYTES || counters.mic_acks != 1)
        return 28;
#endif
    const I30SecureChannel stream = {.send = record, .receive = immediate_receive};
    /* immediate_receive injects an already acquired USB microphone. */
    if (!i30_projection_video(&stream, (CE_HANDLE)1, 0, 0, 1, 1, 0, NULL) ||
        mic_frames != 3 || mic_reads != 3 || mic_closes != 2)
        return 27;
    if (wave_retries != 1)
        return 99;

    /* OPEN, explicit request, close. No intervening source SETUP. */
    Projection probe = {.wire = &channel, .window = (CE_HANDLE)1, .usb_audio = 1, .microphone = 1,
                        .state = STREAMING, .granted_focus = PROJECTED};
    const uint8_t open[] = {0, 7, 8, 1, 16, I30_PROJECTION_MIC_CHANNEL};
    const uint8_t request[] = {0x80, 5, 8, 1, 32, 1};
    const uint8_t done[] = {0x80, 5, 8, 0};
    if (!microphone_message(&probe, CONTROL, OPEN, open, sizeof(open)) ||
        probe.mic_state != OPENED || probe.mic_input)
        return 29;
    if (!microphone_message(&probe, 0, 0x8005, request, sizeof(request)) ||
        mic_last_ok || probe.mic_input)
        return 30;
    probe.rendered = probe.mic_frame_ready = 1;
    probe.window = (CE_HANDLE)2;
    if (!microphone_message(&probe, 0, 0x8005, request, sizeof(request)) ||
        mic_last_ok || probe.mic_input)
        return 31;
    probe.window = (CE_HANDLE)1;
    if (!microphone_message(&probe, 0, 0x8005, request, sizeof(request)) || mic_responses != 3)
        return 32;
#ifdef I30_MIC_DIRECT_TRIAL
    if (!mic_last_ok || !probe.mic_input || !pump_microphone(&probe) || mic_frames != 4 ||
        !pump_microphone(&probe) || mic_frames != 4)
        return 33;
#else
    if (mic_last_ok || probe.mic_input || mic_frames != 3)
        return 34;
#endif
    if (!microphone_message(&probe, 0, 0x8005, done, sizeof(done)) ||
        !mic_last_ok || probe.mic_input || probe.mic_pending || probe.mic_active)
        return 35;

#ifdef I30_MIC_DIRECT_TRIAL
    /* A source-only request must grant explicit, unambiguous credit. */
    const uint8_t missing[] = {0x80,5,8,1};
    const uint8_t zero[] = {0x80,5,8,1,32,0};
    const uint8_t duplicate[] = {0x80,5,8,1,32,0,32,1};
    const uint8_t ec[] = {0x80,5,8,1,16,1,32,1};
    const uint8_t negative[] = {0x80,5,8,1,32,255,255,255,255,15};
#define DENIED(packet) (microphone_message(&probe, 0, 0x8005, packet, sizeof(packet)) && \
    !mic_last_ok && !probe.mic_input && !probe.mic_pending && !probe.mic_active)
    if (!DENIED(missing) || !DENIED(zero) || !DENIED(duplicate) || !DENIED(ec) || !DENIED(negative))
        return 54;
#undef DENIED
    const uint8_t direct[] = {0x80,5,32,3,24,0,8,1,16,0};
    const uint8_t stale_ack[] = {0x80,4,8,1,16,1};
    const uint8_t new_ack[] = {0x80,4,8,2,16,1};
    unsigned before = mic_frames;
    if (!microphone_message(&probe, 0, 0x8005, direct, sizeof(direct)) || !mic_last_ok ||
        !pump_microphone(&probe) || mic_frames != before + 1 ||
        !microphone_message(&probe, 0, 0x8004, stale_ack, sizeof(stale_ack)) ||
        !pump_microphone(&probe) || mic_frames != before + 1 ||
        !microphone_message(&probe, 0, 0x8004, new_ack, sizeof(new_ack)) ||
        !pump_microphone(&probe) || mic_frames != before + 2 ||
        !microphone_message(&probe, 0, 0x8005, zero, sizeof(zero)) ||
        mic_last_ok || probe.mic_input || probe.mic_pending || probe.mic_active ||
        !microphone_message(&probe, 0, 0x8005, done, sizeof(done)) || probe.mic_input)
        return 55;
#endif

    /* Capture authorization must survive a potentially blocking driver call. */
    const uint8_t setup[] = {0x80, 0, 8, 1};
    const uint8_t invalid[] = {0x80, 5, 8, 2};
    if (!microphone_message(&probe, 0, SETUP, setup, sizeof(setup)) ||
        probe.mic_state != CONFIGURED || probe.mic_input)
        return 36;
    if (!microphone_message(&probe, 0, 0x8005, invalid, sizeof(invalid)) ||
        mic_last_ok || probe.mic_input)
        return 37;
    probe.state = CONFIGURED;
    if (!microphone_message(&probe, 0, 0x8005, request, sizeof(request)) ||
        mic_last_ok || probe.mic_input)
        return 38;
    probe.state = STREAMING;
    probe.granted_focus = NATIVE;
    if (!microphone_message(&probe, 0, 0x8005, request, sizeof(request)) ||
        mic_last_ok || probe.mic_input)
        return 39;
    probe.granted_focus = PROJECTED;
    /* Replay the same valid source request on an active stock BT surface.
     * Even a transient device open could interfere with a stock HFP call. */
    unsigned attempts = capture_attempts;
    probe.usb_audio = 0;
    if (!microphone_message(&probe, 0, 0x8005, request, sizeof(request)) ||
        mic_last_ok || probe.mic_input || probe.mic_active || capture_attempts != attempts ||
        probe.mic_state != CONFIGURED)
        return 88;
    probe.usb_audio = 1;
    preempt_capture = &probe;
    unsigned closed = mic_closes;
    if (!microphone_message(&probe, 0, 0x8005, request, sizeof(request)) ||
        mic_last_ok || probe.mic_input || mic_closes != closed + 1)
        return 40;
    preempt_capture = 0;
    probe.window = (CE_HANDLE)1;
    if (!microphone_message(&probe, 0, 0x8005, request, sizeof(request)) ||
        !mic_last_ok || !probe.mic_input)
        return 41;
    unsigned sent = mic_frames;
    preempt_read = &probe;
    if (!pump_microphone(&probe) || probe.mic_active || probe.mic_input ||
        mic_frames != sent || mic_closes != closed + 2)
        return 42;
    preempt_read = 0;
    deny_acquire = 0;
    session.window = (CE_HANDLE)1;
    preempt_acquire = &session;
    unsigned gained = gains, released = releases;
    if (!audio_focus(&session, focus, sizeof(focus)) || gains != gained ||
        session.audio_output || session.audio_focused || releases != released + 1)
        return 43;
    preempt_acquire = 0;
    session.window = (CE_HANDLE)1;
    session.audio_state = STREAMING;
    if (!audio_focus(&session, focus, sizeof(focus)) ||
        !audio_message(&session, 0, STOP, stop, sizeof(stop)) ||
        !audio_message(&session, 0, START, start, sizeof(start)))
        return 44;
    preempt_acquire = &session;
    unsigned queued = writes, lost = losses;
    if (!audio_message(&session, 0, DATA, full, sizeof(full)) || writes != queued ||
        losses != lost + 1 || session.audio_output || session.audio_focused)
        return 45;
    preempt_acquire = 0;
    probe.window = (CE_HANDLE)1;
    probe.microphone = 0;
    if (!microphone_message(&probe, 0, 0x8005, request, sizeof(request)) ||
        mic_last_ok || probe.mic_input)
        return 46;
    probe.microphone = 1;
    if (!microphone_message(&probe, 0, 0x8005, request, sizeof(request)) ||
        !mic_last_ok || !probe.mic_input)
        return 47;
    stop_video(&probe);
    if (probe.mic_input || probe.mic_frame_ready || probe.mic_active)
        return 48;
    probe.state = STREAMING;
    probe.granted_focus = PROJECTED;
    if (!microphone_message(&probe, 0, 0x8005, request, sizeof(request)) ||
        mic_last_ok || probe.mic_input)
        return 49;
    /* A decoded frame without a display target must not rearm capture. */
    probe.window = (CE_HANDLE)2;
    if (!paint_packet(&channel, &probe, DATA, full, sizeof(full)) || probe.mic_frame_ready)
        return 50;
    probe.window = (CE_HANDLE)1;
    if (!paint_packet(&channel, &probe, DATA, full, sizeof(full)) || !probe.mic_frame_ready ||
        !microphone_message(&probe, 0, 0x8005, request, sizeof(request)) ||
        !mic_last_ok || !probe.mic_input)
        return 51;
    /* An empty poll keeps the lease only while the projection stays visible. */
    empty_read = 1;
    closed = mic_closes;
    sent = mic_frames;
    if (!pump_microphone(&probe) || !probe.mic_active || !probe.mic_input ||
        probe.mic_pending || mic_frames != sent || mic_closes != closed)
        return 52;
    preempt_read = &probe;
    if (!pump_microphone(&probe) || probe.mic_active || probe.mic_input ||
        probe.mic_pending || mic_frames != sent || mic_closes != closed + 1)
        return 53;
    preempt_read = 0;
    empty_read = 0;
#ifdef I30_PCM_BACKPRESSURE
    static uint8_t pair[10 + 2 * I30_PLAYBACK_BYTES];
    static Projection burst;
    burst.wire = &channel;
    burst.window = (CE_HANDLE)1;
    burst.audio_state = STREAMING;
    burst.playback = burst.usb_audio = 1;
    unsigned old_acks = acks, old_writes = writes;
    deny_acquire = 0;
    if (!audio_focus(&burst, focus, sizeof(focus)) || !burst.audio_focused)
        return 60;
    pair[10] = 32;
    pair[10 + I30_PLAYBACK_BYTES] = 71;
    busy_writes = 2;
    if (!audio_message(&burst, 0, DATA, pair, sizeof(pair)) || acks != old_acks || writes != old_writes)
        return 61;
    if (last_allocation != 2 * I30_PLAYBACK_BYTES || burst.held_size != last_allocation ||
        burst.held_pcm != held) return 161;
    pair[10] = pair[10 + I30_PLAYBACK_BYTES] = 0;
    if (!pump_audio_credit(&burst) || writes != old_writes || acks != old_acks ||
        !pump_audio_credit(&burst) || writes != old_writes + 1 || pcm_head != 32 || acks != old_acks ||
        !pump_audio_credit(&burst) || writes != old_writes + 2 || pcm_head != 71 || acks != old_acks + 1)
        return 62;
    busy_writes = 1;
    if (!audio_message(&burst, 0, DATA, pair, sizeof(pair)) || !burst.held_pcm)
        return 63;
    burst.window = (CE_HANDLE)2;
    if (!yield_preempted_audio(&burst) || burst.held_pcm || burst.audio_output ||
        !pump_audio_credit(&burst) || writes != old_writes + 2)
        return 64;
    if (acks != old_acks + 2)
        return 65;
    burst.window = (CE_HANDLE)1;
    now = 0xfffffffeU;
    busy_writes = 2;
    if (!audio_focus(&burst, focus, sizeof(focus)) ||
        !audio_message(&burst, 0, DATA, pair, sizeof(pair)) || !burst.held_pcm)
        return 66;
    now += 250;
    if (!pump_audio_credit(&burst) || burst.audio_focused || burst.held_pcm ||
        writes != old_writes + 2 || acks != old_acks + 3)
        return 67;
    if (!audio_focus(&burst, focus, sizeof(focus)) ||
        !audio_message(&burst, 0, DATA, pair, sizeof(pair)) || !burst.held_pcm ||
        !audio_message(&burst, 0, STOP, stop, sizeof(stop)) || burst.held_pcm ||
        acks != old_acks + 3)
        return 68;
    /* The final fragment fills a block we already own. Refusal transfers
     * that block without allocating or retaining the borrowed input. */
    burst.audio_state = STREAMING;
    pair[10] = 47;
    unsigned prior_credit = acks;
    if (!audio_focus(&burst, focus, sizeof(focus)) ||
        !audio_message(&burst, 0, DATA, pair, 14) || burst.audio_used != 4 ||
        burst.audio_block != scratch || acks != prior_credit + 1) return 162;
    unsigned allocated = pcm_allocations, freed = scratch_frees;
    pair[10] = 22;
    pair[10 + I30_PLAYBACK_BYTES - 5] = 89;
    busy_writes = 1;
    if (!audio_message(&burst, 0, DATA, pair, 10 + I30_PLAYBACK_BYTES - 4) ||
        burst.audio_block || burst.held_pcm != scratch || burst.held_size != sizeof(scratch) ||
        burst.audio_used || acks != prior_credit + 1 || pcm_allocations != allocated) return 163;
    pair[10 + I30_PLAYBACK_BYTES - 5] = 0;
    if (!pump_audio_credit(&burst) || burst.held_pcm || pcm_head != 47 || pcm_tail != 89 ||
        scratch_frees != freed + 1 || acks != prior_credit + 2) return 164;
    if (!audio_message(&burst, 0, STOP, stop, sizeof(stop)) ||
        scratch_frees != freed + 1) return 165;
    /* Split block plus trailing input. Keep the partial next block out
     * of the retained allocation and preserve the credit boundary. */
    burst.audio_state = STREAMING;
    prior_credit = acks;
    unsigned freed_large = held_frees;
    pair[10] = 36;
    if (!audio_focus(&burst, focus, sizeof(focus)) ||
        !audio_message(&burst, 0, DATA, pair, 14) || burst.audio_used != 4) return 166;
    busy_writes = 1;
    pair[10] = 54;
    pair[10 + I30_PLAYBACK_BYTES - 4] = 77;
    if (!audio_message(&burst, 0, DATA, pair, 10 + I30_PLAYBACK_BYTES) ||
        burst.held_pcm != held || burst.audio_block != scratch ||
        last_allocation != I30_PLAYBACK_BYTES + 4 || burst.held_size != last_allocation ||
        acks != prior_credit + 1) return 167;
    pair[10 + I30_PLAYBACK_BYTES - 4] = 0;
    if (!pump_audio_credit(&burst) || burst.held_pcm || pcm_head != 36 ||
        held_frees != freed_large + 1 || acks != prior_credit + 2 ||
        burst.audio_used != 4 || burst.audio_block[0] != 77) return 168;
    if (!audio_message(&burst, 0, STOP, stop, sizeof(stop)) ||
        held_frees != freed_large + 1 || scratch_frees != freed + 2) return 169;
#endif
#ifdef I30_FIELD_ACCEL_DETAIL
    Projection watch = {.diag = &counters, .wire = &channel, .window = (CE_HANDLE)1,
                        .usb_audio = 1, .playback = 1, .audio_state = CONFIGURED};
    const uint8_t begin_music[] = {0x80, 1, 8, 3, 16, 0};
    const uint8_t end_music[] = {0x80, 2};
    now = 0xffffff00U;
    if (!audio_focus(&watch, focus, sizeof(focus)) || !watch.music_wait)
        return 71;
    now += 999;
    check_music_start(&watch);
    if (!watch.music_wait || !audio_focus(&watch, focus, sizeof(focus)))
        return 72;
    ++now;
    unsigned before_gain = gains;
    check_music_start(&watch);
    if (watch.music_wait || gains != before_gain)
        return 73;
    if (!audio_focus(&watch, focus, sizeof(focus)) || !watch.music_wait ||
        !audio_message(&watch, 0, START, begin_music, sizeof(begin_music)) || watch.music_wait)
        return 74;
    if (!audio_message(&watch, 0, STOP, end_music, sizeof(end_music)) ||
        !audio_focus(&watch, focus, sizeof(focus)) || !watch.music_wait ||
        !audio_message(&watch, 0, STOP, end_music, sizeof(end_music)) || watch.music_wait)
        return 75;
    if (!audio_focus(&watch, focus, sizeof(focus)) || !watch.music_wait)
        return 76;
    watch.window = (CE_HANDLE)2;
    check_music_start(&watch);
    if (watch.music_wait)
        return 77;
    release_audio(&watch);
#endif
    /* The driver may reject the explicitly selected USB route while stock
     * playback or a call owns a wave device. The two leases are independent. */
    Projection contention = {.wire = &channel, .window = (CE_HANDLE)1, .playback = 1, .microphone = 1,
                             .state = STREAMING, .audio_state = STREAMING, .mic_state = CONFIGURED,
                             .granted_focus = PROJECTED, .mic_frame_ready = 1, .usb_audio = 1};
    unsigned playback_attempts = acquires;
    unsigned input_attempts = capture_attempts;
    unsigned playback_releases = releases;
    unsigned input_releases = mic_closes;
    deny_capture = deny_acquire = 1;
    if (!audio_focus(&contention, focus, sizeof(focus)) ||
        !microphone_message(&contention, 0, 0x8005, request, sizeof(request)) ||
        contention.audio_focused || contention.audio_output || mic_last_ok ||
        contention.mic_input || contention.mic_active || contention.mic_session ||
        acquires != playback_attempts + 1 || capture_attempts != input_attempts + 1 ||
        releases != playback_releases || mic_closes != input_releases)
        return 91;
    deny_acquire = 0;
    if (!audio_focus(&contention, focus, sizeof(focus)) ||
        !microphone_message(&contention, 0, 0x8005, request, sizeof(request)) ||
        !contention.audio_focused || contention.audio_output != &device || mic_last_ok ||
        contention.mic_input || contention.mic_active || contention.mic_session ||
        releases != playback_releases || mic_closes != input_releases)
        return 92;
    deny_capture = 0;
    if (!microphone_message(&contention, 0, 0x8005, request, sizeof(request)) ||
        !mic_last_ok || contention.mic_input != &capture || !contention.mic_active ||
        contention.mic_session != 1 || acquires != playback_attempts + 2 ||
        capture_attempts != input_attempts + 3)
        return 93;
    stop_microphone(&contention);
    release_audio(&contention);
    if (releases != playback_releases + 1 || mic_closes != input_releases + 1)
        return 94;

    Projection stock_route = {.wire = &channel, .window = (CE_HANDLE)1, .playback = 1, .microphone = 1,
                              .state = STREAMING, .audio_state = STREAMING, .mic_state = CONFIGURED,
                              .granted_focus = PROJECTED, .mic_frame_ready = 1};
    playback_attempts = acquires;
    input_attempts = capture_attempts;
    unsigned stock_acks = acks;
    if (!audio_focus(&stock_route, focus, sizeof(focus)) ||
        !microphone_message(&stock_route, 0, 0x8005, request, sizeof(request)) ||
        !audio_message(&stock_route, 0, DATA, pcm, sizeof(pcm)) ||
        stock_route.audio_focused || stock_route.audio_output || mic_last_ok ||
        stock_route.mic_input || stock_route.mic_active || acks != stock_acks + 1 ||
        acquires != playback_attempts || capture_attempts != input_attempts)
        return 95;

    for (unsigned backing_driver_fails = 0; backing_driver_fails <= 1; ++backing_driver_fails) {
        unsigned failed_writes = 0;
        const I30SecureChannel failing = {.context = &failed_writes, .send = reject_stock_focus};
        Projection losing = {.wire = &failing, .window = (CE_HANDLE)2, .usb_audio = 1,
                             .state = STREAMING, .requested_focus = PROJECTED, .granted_focus = PROJECTED,
                             .audio_focused = 1, .audio_output = &device, .mic_frame_ready = 1,
                             .mic_active = 1, .mic_pending = 1, .mic_input = &capture};
        playback_releases = releases;
        input_releases = mic_closes;
        fail_wave_release = backing_driver_fails;
        if (poll_projection(&losing) || failed_writes != 1 ||
            losing.audio_output || losing.audio_focused || losing.mic_input || losing.mic_active ||
            losing.mic_pending || losing.mic_frame_ready ||
            releases != playback_releases + 1 || mic_closes != input_releases + 1)
            return 96 + backing_driver_fails;
        release_audio(&losing);
        stop_microphone(&losing);
        if (releases != playback_releases + 1 || mic_closes != input_releases + 1)
            return 98;
    }
    fail_wave_release = 0;
    return 0;
}
