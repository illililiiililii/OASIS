/* Mock WinMM ownership and retry. The ARM fixture includes the WinCE backend. */
#ifdef I30_WAVE_ARM_TEST
#define I30_CE_WAVE_NATIVE 1
#define I30_CE_WAVE_CAPTURE 1
#if !defined(OASIS_WAVE_REFERENCE141) && !defined(I30_DEVICE_BUILD)
#define OASIS_LEASE141 1
#endif
#include "../src/ce/ce_wave.c"
#include "../src/ce/experiments/ce_guidance_trial.h"
#define WINAPI
#define TRUE 1
#define FALSE 0
#define assert(condition) do { if (!(condition)) __builtin_trap(); } while (0)
typedef HWAVEOUT *LPHWAVEOUT;
typedef HWAVEIN *LPHWAVEIN;
typedef const WAVEFORMATEX *LPCWAVEFORMATEX;
typedef WAVEHDR *LPWAVEHDR;
typedef uintptr_t DWORD_PTR;
#else
#include "ce_wave.h"
#include <assert.h>
#include <stdio.h>
#endif

typedef enum { OPEN, PREPARE, QUEUE, START, RESET, UNPREPARE, CLOSE } Step;
typedef struct {
    unsigned calls[CLOSE + 1];
    WAVEHDR *slots[I30_PLAYBACK_SLOTS];
    Step fail;
    unsigned fail_call;
    BOOL live;
} Driver;

static Driver output, input;
static unsigned check_playback_collision, playback_collision_checked;

#ifdef I30_WAVE_ARM_TEST
static I30Playback playback_storage;
static I30Capture capture_storage;
static unsigned playback_allocated, capture_allocated;
#ifdef I30_DEVICE_BUILD
static unsigned fail_out_free, fail_in_free;
#endif

int32_t InterlockedExchange(volatile int32_t *value, int32_t update)
{
    int32_t old = *value;
    *value = update;
    return old;
}

int32_t InterlockedCompareExchange(volatile int32_t *value, int32_t update, int32_t expected)
{
    return *value == expected ? InterlockedExchange(value, update) : *value;
}

void *LocalAlloc(uint32_t flags, uint32_t size)
{
    (void)flags;
    if (size == sizeof(playback_storage)) {
        assert(!playback_allocated);
        playback_allocated = 1;
        return memset(&playback_storage, 0, size);
    }
    assert(size == sizeof(capture_storage) && !capture_allocated);
    capture_allocated = 1;
    return memset(&capture_storage, 0, size);
}

void *LocalFree(void *storage)
{
    if (storage == &playback_storage) {
        assert(playback_allocated && !output.live);
#ifdef I30_DEVICE_BUILD
        if (fail_out_free) {
            --fail_out_free;
            assert(!i30_playback_acquire());
            assert(i30_playback_release(storage) == MMSYSERR_INVALHANDLE);
            return storage;
        }
#endif
        playback_allocated = 0;
    } else {
        assert(storage == &capture_storage && capture_allocated && !input.live);
#ifdef I30_DEVICE_BUILD
        if (fail_in_free) {
            --fail_in_free;
            assert(!i30_capture_acquire());
            assert(i30_capture_release(storage) == MMSYSERR_INVALHANDLE);
            return storage;
        }
#endif
        capture_allocated = 0;
    }
    return NULL;
}
#endif

static MMRESULT request(Driver *driver, Step step)
{
    unsigned call = ++driver->calls[step];
    if (driver == &output && step == CLOSE && check_playback_collision) {
        check_playback_collision = 0;
        assert(i30_playback_acquire() == NULL);
#ifdef OASIS_LEASE141
        assert(i30_playback_release(&playback_storage) == MMSYSERR_INVALHANDLE);
#endif
        ++playback_collision_checked;
    }
    return driver->fail_call && driver->fail == step && call >= driver->fail_call ?
           WAVERR_STILLPLAYING : MMSYSERR_NOERROR;
}

static MMRESULT open_wave(Driver *driver)
{
    MMRESULT result = request(driver, OPEN);
    assert(!driver->live);
    if (!result)
        driver->live = TRUE;
    return result;
}

static MMRESULT prepare(Driver *driver, WAVEHDR *header)
{
    assert(driver->live && header->lpData);
    MMRESULT result = request(driver, PREPARE);
    if (result)
        return result;
    for (unsigned i = 0; i < I30_PLAYBACK_SLOTS; ++i) {
        if (!driver->slots[i]) {
            driver->slots[i] = header;
            header->dwFlags = WHDR_PREPARED;
            return 0;
        }
    }
    assert(!"too many prepared wave headers");
    return MMSYSERR_ERROR;
}

static MMRESULT queue(Driver *driver, WAVEHDR *header)
{
    assert(driver->live && header->dwFlags & WHDR_PREPARED);
    MMRESULT result = request(driver, QUEUE);
    if (!result)
        header->dwFlags = WHDR_PREPARED | WHDR_INQUEUE;
    return result;
}

static MMRESULT reset(Driver *driver)
{
    assert(driver->live);
    MMRESULT result = request(driver, RESET);
    if (!result)
        for (unsigned i = 0; i < I30_PLAYBACK_SLOTS; ++i)
            if (driver->slots[i])
                driver->slots[i]->dwFlags &= ~WHDR_INQUEUE;
    return result;
}

static MMRESULT unprepare(Driver *driver, WAVEHDR *header)
{
    assert(driver->live && !(header->dwFlags & WHDR_INQUEUE));
    MMRESULT result = request(driver, UNPREPARE);
    if (result)
        return result;
    for (unsigned i = 0; i < I30_PLAYBACK_SLOTS; ++i) {
        if (driver->slots[i] == header) {
            driver->slots[i] = NULL;
            header->dwFlags = 0;
            return 0;
        }
    }
    assert(!"unprepare attempted twice");
    return MMSYSERR_ERROR;
}

static MMRESULT close_wave(Driver *driver)
{
    assert(driver->live);
    for (unsigned i = 0; i < I30_PLAYBACK_SLOTS; ++i)
        assert(!driver->slots[i]);
    MMRESULT result = request(driver, CLOSE);
    if (!result)
        driver->live = FALSE;
    return result;
}

static unsigned query117, reject117;

MMRESULT WINAPI waveOutOpen(LPHWAVEOUT handle, UINT device, LPCWAVEFORMATEX fmt,
                            DWORD_PTR callback, DWORD_PTR context, DWORD flags)
{
    assert(fmt->nSamplesPerSec == 48000 && fmt->nChannels == 2);
    assert(fmt->wBitsPerSample == 16 && fmt->nBlockAlign == 4 && fmt->nAvgBytesPerSec == 192000);
#ifdef OASIS_CLOSED117
    assert(device == 1);
#else
    assert(device == WAVE_MAPPER);
#endif
    if (flags == WAVE_FORMAT_QUERY) {
        assert(!handle && !callback && !context);
        ++query117;
        return reject117 ? MMSYSERR_INVALPARAM : MMSYSERR_NOERROR;
    }
    assert(handle && flags == CALLBACK_NULL);
    *handle = (HWAVEOUT)&output;
    return open_wave(&output);
}

MMRESULT WINAPI waveInOpen(LPHWAVEIN handle, UINT device, LPCWAVEFORMATEX fmt,
                           DWORD_PTR callback, DWORD_PTR context, DWORD flags)
{
    assert(fmt->nSamplesPerSec == 16000 && fmt->nChannels == 1);
    assert(device == WAVE_MAPPER);
    *handle = (HWAVEIN)&input;
    return open_wave(&input);
}

MMRESULT WINAPI waveOutPrepareHeader(HWAVEOUT h, LPWAVEHDR p, UINT n) { return prepare(&output, p); }
MMRESULT WINAPI waveOutWrite(HWAVEOUT h, LPWAVEHDR p, UINT n) { return queue(&output, p); }
MMRESULT WINAPI waveOutReset(HWAVEOUT h) { return reset(&output); }
MMRESULT WINAPI waveOutUnprepareHeader(HWAVEOUT h, LPWAVEHDR p, UINT n) { return unprepare(&output, p); }
MMRESULT WINAPI waveOutClose(HWAVEOUT h) { return close_wave(&output); }
MMRESULT WINAPI waveInPrepareHeader(HWAVEIN h, LPWAVEHDR p, UINT n) { return prepare(&input, p); }
MMRESULT WINAPI waveInAddBuffer(HWAVEIN h, LPWAVEHDR p, UINT n) { return queue(&input, p); }
MMRESULT WINAPI waveInStart(HWAVEIN h) { return request(&input, START); }
MMRESULT WINAPI waveInReset(HWAVEIN h) { return reset(&input); }
MMRESULT WINAPI waveInUnprepareHeader(HWAVEIN h, LPWAVEHDR p, UINT n) { return unprepare(&input, p); }
MMRESULT WINAPI waveInClose(HWAVEIN h) { return close_wave(&input); }

static BOOL lost_before_queue(void *context)
{
    I30Playback *out = context;
    assert(out->cursor == 0 && (BYTE)out->slots[0].lpData[0] == 17);
    return FALSE;
}

static unsigned fault96;
static BOOL slot_changed(void *context)
{
    I30Playback *player = context;
    WAVEHDR *slot = &player->slots[0];
    assert(player->data[0][0] == 17 && player->cursor == 0);
    switch (fault96) {
    case 0: slot->dwFlags |= WHDR_INQUEUE; break;
    case 1: slot->dwFlags &= ~WHDR_PREPARED; break;
    case 2: slot->lpData = (LPSTR)player->data[1]; break;
    case 3: --slot->dwBufferLength; break;
    case 4: player->prepared &= ~1U; break;
    case 5: player->cursor = 1; break;
    case 6: player->handle = (HWAVEOUT)&input; break;
    case 7: player->reset_done = TRUE; break;
    case 8: player->closing = TRUE; break;
    default: assert(0);
    }
    return TRUE;
}

static void playback_rechecks_lease(void)
{
    static const BYTE pcm[I30_PLAYBACK_BYTES] = {17};
    output = (Driver){0};
    I30Playback *player = i30_playback_acquire();
    assert(player && !player->cursor);
    WAVEHDR original = player->slots[0];
    player->cursor = I30_PLAYBACK_SLOTS;
    assert(i30_playback_write(player, pcm, sizeof(pcm)) == MMSYSERR_INVALHANDLE);
    player->cursor = 0;
    player->slots[0].lpData = (LPSTR)player->data[1];
    assert(i30_playback_write(player, pcm, sizeof(pcm)) == MMSYSERR_INVALPARAM);
    assert(!player->data[1][0]);
    player->slots[0] = original;
    player->submit_context = player;
    player->can_submit = slot_changed;
    for (fault96 = 0; fault96 < 9; ++fault96) {
        MMRESULT expected = !fault96 ? WAVERR_STILLPLAYING :
            fault96 < 4 ? MMSYSERR_INVALPARAM : MMSYSERR_INVALHANDLE;
        assert(i30_playback_write(player, pcm, sizeof(pcm)) == expected);
        assert(!output.calls[QUEUE] && !player->data[1][0]);
        player->slots[0] = original;
        player->cursor = player->closing = player->reset_done = 0;
        player->handle = (HWAVEOUT)&output;
        player->prepared = (1U << I30_PLAYBACK_SLOTS) - 1U;
    }
    player->can_submit = NULL;
    player->submit_context = NULL;
    assert(i30_playback_write(player, pcm, sizeof(pcm)) == MMSYSERR_NOERROR);
    assert(output.calls[QUEUE] == 1 && player->cursor == 1);
    assert(!i30_playback_release(player));
}

/* Memory-only channel isolation. No vehicle input, generated sound,
 * physical driver or change to the global balance. */
static void playback_stereo_isolation(void)
{
    static BYTE pcm[I30_PLAYBACK_BYTES];
    output = (Driver){0};
    I30Playback *player = i30_playback_acquire();
    assert(player && !player->cursor && sizeof(pcm) == 960 * 4);
    for (unsigned channel = 0; channel < 2; ++channel) {
        for (unsigned i = 0; i < sizeof(pcm); i += 4) {
            pcm[i] = pcm[i+1] = pcm[i+2] = pcm[i+3] = 0;
            pcm[i+2*channel] = (BYTE)(1 + (i/4)%251);
            pcm[i+2*channel+1] = (BYTE)(channel+1);
        }
        assert(!i30_playback_write(player, pcm, sizeof(pcm)));
    }
    assert(output.calls[QUEUE] == 2 && player->cursor == 2);
    for (unsigned channel = 0; channel < 2; ++channel) {
        const WAVEHDR *slot = output.slots[channel];
        const BYTE *data = (const BYTE *)slot->lpData;
        assert((slot->dwFlags & WHDR_INQUEUE) && slot->dwBufferLength == sizeof(pcm));
        for (unsigned i = 0; i < sizeof(pcm); i += 4) {
            unsigned active = i + 2*channel, opposite = i + 2*(1-channel);
            assert(data[active] == 1 + (i/4)%251 && data[active+1] == channel+1);
            assert(!data[opposite] && !data[opposite+1]);
        }
    }
    assert(!i30_playback_release(player));
}

static BOOL lose_completion(void *context)
{
    I30Playback *player = context;
    player->slots[player->cursor].dwFlags &= ~WHDR_DONE;
    return TRUE;
}

static void playback_waits_for_done(void)
{
    static const BYTE first[I30_PLAYBACK_BYTES] = {17};
    static const BYTE retry[I30_PLAYBACK_BYTES] = {29};
    output = (Driver){0};
    I30Playback *player = i30_playback_acquire();
    assert(player);
    /* Failure before the first successful write never transfers ownership. */
    output.fail = QUEUE;
    output.fail_call = 1;
    assert(i30_playback_write(player, first, sizeof(first)) != MMSYSERR_NOERROR);
    assert(!player->cursor);
    output.fail_call = 0;
    for (unsigned i = 0; i < I30_PLAYBACK_SLOTS; ++i)
        assert(!i30_playback_write(player, first, sizeof(first)));
#ifdef OASIS_RECYCLE147
    /* A released slot alone cannot prove the driver accepted its reuse. */
    assert(!player->recycled && !player->cursor);
    output.slots[0]->dwFlags = WHDR_PREPARED | WHDR_DONE;
    output.fail_call = I30_PLAYBACK_SLOTS + 2U;
    assert(i30_playback_write(player, first, sizeof(first)) != MMSYSERR_NOERROR);
    assert(!player->recycled && !player->cursor && output.calls[QUEUE] == output.fail_call);
    output.fail_call = 0;
    const unsigned submitted = I30_PLAYBACK_SLOTS + 2U;
#else
    const unsigned submitted = I30_PLAYBACK_SLOTS + 1U;
#endif
    for (unsigned i = 0; i < I30_PLAYBACK_SLOTS; ++i) {
        WAVEHDR *slot = output.slots[i];
        assert(player->cursor == i);
        slot->dwFlags = WHDR_PREPARED; /* INQUEUE cleared before DONE */
        assert(i30_playback_write(player, retry, sizeof(retry)) == WAVERR_STILLPLAYING);
        assert(player->data[i][0] == 17 && output.calls[QUEUE] == submitted + i);
        slot->dwFlags |= WHDR_DONE | WHDR_INQUEUE;
        assert(i30_playback_write(player, retry, sizeof(retry)) == WAVERR_STILLPLAYING);
        assert(player->data[i][0] == 17 && output.calls[QUEUE] == submitted + i);
        slot->dwFlags = WHDR_PREPARED | WHDR_DONE;
        player->can_submit = lose_completion;
        player->submit_context = player;
        assert(i30_playback_write(player, retry, sizeof(retry)) == WAVERR_STILLPLAYING);
        assert(player->cursor == i && output.calls[QUEUE] == submitted + i);
        player->can_submit = NULL;
        player->submit_context = NULL;
        slot->dwFlags |= WHDR_DONE;
#ifdef OASIS_RECYCLE147
        assert(player->recycled == (i != 0));
#endif
        assert(!i30_playback_write(player, retry, sizeof(retry)));
#ifdef OASIS_RECYCLE147
        assert(player->recycled);
#endif
        assert(output.calls[QUEUE] == submitted + i + 1U && player->data[i][0] == 29);
    }
    output.fail = RESET;
    output.fail_call = 1;
    assert(i30_playback_release(player) == WAVERR_STILLPLAYING);
    output.fail_call = 0;
    assert(i30_playback_acquire() == player);
#ifdef OASIS_RECYCLE147
    assert(!player->recycled);
#endif
    assert(!i30_playback_write(player, first, sizeof(first)));
    assert(!i30_playback_release(player));
}

#ifdef OASIS_PC_PACKET196
static void exact_packet_lengths(void)
{
    static const BYTE pcm[I30_PLAYBACK_BYTES]={63};
    output=(Driver){0};
    I30Playback *p=i30_playback_acquire();
    assert(p && !p->cursor);
    assert(i30_playback_write(p,pcm,0)==MMSYSERR_INVALPARAM);
    assert(i30_playback_write(p,pcm,196)==MMSYSERR_INVALPARAM);
    assert(i30_playback_write(p,pcm,sizeof(pcm)+192)==MMSYSERR_INVALPARAM);
    assert(!p->cursor && !output.calls[QUEUE]);
    for (unsigned ms=1;ms<=20;++ms) {
        unsigned i=p->cursor;
        WAVEHDR *s=&p->slots[i];
        if (ms>I30_PLAYBACK_SLOTS) {
            assert(s->dwBufferLength==192U*(ms-I30_PLAYBACK_SLOTS));
            assert(i30_playback_write(p,pcm,ms*192U)==WAVERR_STILLPLAYING);
            s->dwFlags=WHDR_PREPARED|WHDR_DONE;
        }
        DWORD stored=s->dwBufferLength;
        s->dwBufferLength=stored==192U ? 384U : 192U;
        assert(i30_playback_write(p,pcm,ms*192U)==MMSYSERR_INVALPARAM);
        assert(p->cursor==i && output.calls[QUEUE]==ms-1U);
        s->dwBufferLength=stored;
        assert(!i30_playback_write(p,pcm,ms*192U));
        assert(s->dwBufferLength==192U*ms && output.calls[QUEUE]==ms);
    }
    assert(!i30_playback_release(p));
}
#endif

static void playback_disconnect(Step failure, unsigned call)
{
    output = (Driver){0};
    I30Playback *player = i30_playback_acquire();
    const BYTE block[I30_PLAYBACK_BYTES] = {17};
    assert(player && !i30_playback_acquire());
    player->can_submit = lost_before_queue;
    player->submit_context = player;
    assert(i30_playback_write(player, block, sizeof(block)) == MMSYSERR_ALLOCATED);
    assert(!player->cursor && !output.calls[QUEUE] && !(player->slots[0].dwFlags & WHDR_INQUEUE));
    player->can_submit = NULL;
    player->submit_context = NULL;
    assert(!i30_playback_write(player, block, sizeof(block)));
    output.fail = failure;
    output.fail_call = call;
    assert(i30_playback_release(player) == WAVERR_STILLPLAYING);
    for (unsigned retry = 0; retry < 4; ++retry)
        assert(!i30_playback_acquire() && output.calls[OPEN] == 1);
    if (failure == RESET) {
        assert(!output.calls[UNPREPARE] && !output.calls[CLOSE]);
        assert(output.slots[0]->dwFlags & WHDR_INQUEUE);
        assert((unsigned char)output.slots[0]->lpData[0] == 17);
    } else {
        assert(output.calls[RESET] == 1);
    }
    output.fail_call = 0;
    assert(i30_playback_acquire() == player);
    assert(output.calls[OPEN] == 2 && player->prepared == (1U << I30_PLAYBACK_SLOTS) - 1U);
    assert(!i30_playback_release(player) && !output.live);
}

static void capture_start_failure(Step failure, unsigned call)
{
    input = (Driver){0};
    input.fail = failure;
    input.fail_call = call;
    assert(!i30_capture_acquire() && !input.live);
    input.fail_call = 0;
    I30Capture *recording = i30_capture_acquire();
    assert(recording && !i30_capture_release(recording));
}

static void capture_disconnect(Step failure, unsigned call)
{
    input = (Driver){0};
    I30Capture *recording = i30_capture_acquire();
    assert(recording && !i30_capture_acquire());
    input.fail = failure;
    input.fail_call = call;
    assert(i30_capture_release(recording) == WAVERR_STILLPLAYING && !i30_capture_acquire());
    assert(input.calls[OPEN] == 1);
    if (failure == RESET)
        assert(input.slots[2]->dwFlags & WHDR_INQUEUE);
    else
        assert(input.calls[RESET] == 1);
    input.fail_call = 0;
    assert(i30_capture_acquire() == recording && !i30_capture_release(recording));
}

static void capture_waits_for_ownership(void)
{
    input = (Driver){0};
    I30Capture *in = i30_capture_acquire();
    assert(in);
    WAVEHDR *header = input.slots[0];
    unsigned queued = input.calls[QUEUE];
    BYTE pcm[I30_CAPTURE_BYTES] = {0xa5};
    DWORD size = 1;
    header->lpData[0] = 0x42;
    header->dwBytesRecorded = sizeof(pcm);
    header->dwFlags |= WHDR_DONE; /* Simulate completion before ownership returns. */
    assert(!i30_capture_read(in, pcm, sizeof(pcm), &size));
    assert(!size && pcm[0] == 0xa5 && !in->cursor && input.calls[QUEUE] == queued);
    header->dwFlags &= ~WHDR_INQUEUE;
    for (unsigned i = 0; i < 9; ++i) {
        const WAVEHDR saved = *header;
        const UINT prepared = in->prepared;
        size = 1;
        switch (i) {
        case 0: in->cursor = I30_WAVE_SLOTS; break;
        case 1: in->prepared &= ~1U; break;
        case 2: in->reset_done = TRUE; break;
        case 3: header->dwFlags &= ~WHDR_PREPARED; break;
        case 4: header->lpData = input.slots[1]->lpData; break;
        case 5: --header->dwBufferLength; break;
        case 6: header->dwBytesRecorded = 1; break;
        case 7: header->dwBytesRecorded = sizeof(pcm) + 2; break;
        case 8: break;
        }
        MMRESULT rc = i30_capture_read(i==8 ? NULL : in, pcm, sizeof(pcm), &size);
        assert(rc == ((i<3 || i==8) ? MMSYSERR_INVALHANDLE :
                      i<6 ? MMSYSERR_INVALPARAM : MMSYSERR_ERROR));
        assert(!size && pcm[0] == 0xa5 && input.calls[QUEUE] == queued);
        assert(in->cursor == (i ? 0 : I30_WAVE_SLOTS));
        *header = saved;
        in->cursor = 0;
        in->prepared = prepared;
        in->reset_done = FALSE;
    }
    assert(!i30_capture_read(in, pcm, sizeof(pcm), &size));
    assert(size == sizeof(pcm) && pcm[0] == 0x42 && in->cursor == 1 &&
           input.calls[QUEUE] == queued + 1);
    assert(!i30_capture_release(in) && !input.live);
}

static void retry_without_acquiring(void)
{
    output = (Driver){0};
    input = (Driver){0};
    I30Playback *out = i30_playback_acquire();
    I30Capture *in = i30_capture_acquire();
    assert(out && in);
#ifdef OASIS_LEASE141
    static I30Playback other_output;
    static I30Capture other_input;
    assert(i30_playback_release(NULL) == MMSYSERR_INVALHANDLE);
    assert(i30_capture_release(NULL) == MMSYSERR_INVALHANDLE);
    assert(i30_playback_release(&other_output) == MMSYSERR_INVALHANDLE);
    assert(i30_capture_release(&other_input) == MMSYSERR_INVALHANDLE);
    assert(!i30_playback_acquire() && !i30_capture_acquire());
#endif
    input.fail = CLOSE;
    input.fail_call = 1;
    assert(i30_capture_release(in) == WAVERR_STILLPLAYING);
#ifdef OASIS_LEASE141
    assert(i30_capture_release(in) == MMSYSERR_INVALHANDLE && input.calls[CLOSE] == 1);
#endif
    i30_wave_retry_pending();
    assert(output.live && output.calls[RESET] == 0 && output.calls[CLOSE] == 0);
    assert(input.live && input.calls[OPEN] == 1 && input.calls[CLOSE] == 2 && input.calls[RESET] == 1);

    input.fail_call = 0;
    i30_wave_retry_pending();
    assert(!input.live && input.calls[OPEN] == 1 && input.calls[CLOSE] == 3 && input.calls[RESET] == 1);
    in = i30_capture_acquire();
    assert(in && input.calls[OPEN] == 2);
    output.fail = RESET;
    output.fail_call = 1;
    assert(i30_playback_release(out) == WAVERR_STILLPLAYING);
#ifdef OASIS_LEASE141
    assert(i30_playback_release(out) == MMSYSERR_INVALHANDLE && output.calls[RESET] == 1);
#endif
    i30_wave_retry_pending();
    assert(input.live && input.calls[CLOSE] == 3 && input.calls[RESET] == 1);
    assert(output.live && output.calls[OPEN] == 1 && output.calls[RESET] == 2 && !output.calls[CLOSE]);

    output.fail_call = 0;
    check_playback_collision = 1;
    i30_wave_retry_pending();
    assert(playback_collision_checked == 1);
    assert(!output.live && output.calls[CLOSE] == 1 && output.calls[OPEN] == 1);
    i30_wave_retry_pending();
    assert(output.calls[CLOSE] == 1 && input.calls[CLOSE] == 3);
    assert(!i30_capture_release(in) && !input.live);
}

#ifdef I30_WAVE_ARM_TEST
static unsigned write_mixed_block(void *context, const uint8_t *pcm, size_t bytes)
{
    MMRESULT result = i30_playback_write(context, pcm, (DWORD)bytes);
    return result == MMSYSERR_NOERROR ? 0U : result == WAVERR_STILLPLAYING ? 1U : 2U;
}

static void expect_output_block(const WAVEHDR *header, unsigned sample)
{
    const BYTE *bytes = (const BYTE *)header->lpData;
    assert(header->dwBufferLength == I30_PLAYBACK_BYTES);
    assert(header->dwFlags & WHDR_INQUEUE);
    for (unsigned offset = 0; offset < I30_PLAYBACK_BYTES; offset += 2U)
        assert((bytes[offset] | ((unsigned)bytes[offset + 1U] << 8)) == sample);
}

static void mixed_playback_keeps_driver_owned_slots(void)
{
    output = (Driver){0};
    I30Playback *player = i30_playback_acquire();
    assert(player && !i30_playback_acquire() && output.calls[OPEN] == 1);
    I30GuidanceTrial mixer;
    i30_trial_init(&mixer);
    assert(i30_trial_start(&mixer, I30_MIX_MEDIA, 10) == 0);
    assert(i30_trial_start(&mixer, I30_MIX_GUIDANCE, 11) == 0);
    uint8_t media[I30_PLAYBACK_BYTES], guidance[I30_PLAYBACK_BYTES / 6U];
    for (unsigned i = 0; i < sizeof(media); i += 2U) {
        media[i] = 0x20U;
        media[i + 1U] = 0x4eU; /* 20000 */
    }
    for (unsigned i = 0; i < sizeof(guidance); i += 2U) {
        guidance[i] = 0x80U;
        guidance[i + 1U] = 0x3eU; /* 16000 */
    }
    for (unsigned slot = 0; slot <= I30_PLAYBACK_SLOTS; ++slot) {
        size_t consumed;
        if (slot == I30_PLAYBACK_SLOTS)
            memset(guidance, 0, sizeof(guidance)); /* Make the busy write different from slot zero. */
        assert(i30_trial_push(&mixer, I30_MIX_MEDIA, 10, media, sizeof(media), &consumed) == 1);
        assert(consumed == sizeof(media));
        assert(i30_trial_push(&mixer, I30_MIX_GUIDANCE, 11, guidance, sizeof(guidance), &consumed) == 1);
        assert(consumed == sizeof(guidance));
        const int last = slot == I30_PLAYBACK_SLOTS - 1U;
        if (last)
            assert(i30_trial_stop(&mixer, 2U) == 0); /* Clear only guidance before the next write. */
        const int written = i30_trial_render(&mixer, write_mixed_block, player);
        if (slot < I30_PLAYBACK_SLOTS) {
            assert(written == 1 && output.calls[QUEUE] == slot + 1U);
            expect_output_block(output.slots[slot], last ? 20000U : 32767U);
        } else {
            assert(written == 0 && output.calls[QUEUE] == I30_PLAYBACK_SLOTS);
            assert(mixer.queue.used[I30_MIX_MEDIA] == I30_PLAYBACK_BYTES);
        }
        if (last)
            assert(i30_trial_start(&mixer, I30_MIX_GUIDANCE, 11) == 0);
        expect_output_block(output.slots[0], 32767U);
    }
    assert(output.slots[0]->lpData != (LPSTR)mixer.output);
    output.slots[0]->dwFlags = WHDR_PREPARED | WHDR_DONE;
    assert(i30_trial_render(&mixer, write_mixed_block, player) == 1);
    expect_output_block(output.slots[0], 20000U);

    assert(i30_trial_stop(&mixer, 3U) == 0); /* Projection focus loss drops app-owned PCM. */
    output.fail = RESET;
    output.fail_call = 1;
    assert(i30_playback_release(player) == WAVERR_STILLPLAYING);
    assert(playback_allocated && output.live && !output.calls[UNPREPARE] && !output.calls[CLOSE]);
    expect_output_block(output.slots[0], 20000U);
    expect_output_block(output.slots[I30_PLAYBACK_SLOTS - 1U], 20000U);
    assert(output.slots[I30_PLAYBACK_SLOTS - 1U]->dwFlags & WHDR_INQUEUE);
    assert(!i30_playback_acquire() && output.calls[OPEN] == 1);
    output.fail_call = 0;
    i30_wave_retry_pending();
    assert(!playback_allocated && !output.live && output.calls[CLOSE] == 1);
}
#endif

#if defined(I30_WAVE_ARM_TEST) && defined(I30_DEVICE_BUILD)
#ifdef OASIS_WAVE_SOAK158
/* Fail a different driver operation on each route before failing both
 * heap returns. No simulated timeouts or resets of the actual lease state. */
static void paired_disconnect_soak(void)
{
    static const BYTE pcm[I30_PLAYBACK_BYTES] = {19};
    for (unsigned n = 0; n < 256; ++n) {
#ifdef I30_DEVICE_ROUTE_STATUS
        assert(i30_playback_observation_clear());
#endif
        input = output = (Driver){0};
        I30Playback *out = i30_playback_acquire();
        I30Capture *in = i30_capture_acquire();
        assert(out && in && !i30_playback_write(out, pcm, sizeof(pcm)));
#ifdef I30_DEVICE_ROUTE_STATUS
        assert(!i30_playback_observation_clear() && playback_lease == WAVE_OWNED);
#endif
        output.fail = (Step)(RESET + n%3);
        input.fail = (Step)(RESET + (n+1)%3);
        output.fail_call = output.fail == UNPREPARE ? 1+n%I30_PLAYBACK_SLOTS : 1;
        input.fail_call = input.fail == UNPREPARE ? 1+(n/3)%I30_WAVE_SLOTS : 1;
        assert(i30_playback_release(out) == WAVERR_STILLPLAYING && output.live);
        assert(i30_capture_release(in) == WAVERR_STILLPLAYING && input.live);
        assert(retained_playback == out && retained_capture == in);
#ifdef I30_DEVICE_ROUTE_STATUS
        assert(!i30_playback_observation_clear() && playback_lease == WAVE_IDLE);
#endif
        output.fail_call = input.fail_call = 0;
        fail_out_free = fail_in_free = 1;
        i30_wave_retry_pending();
        assert(!output.live && !input.live && !retained_playback && !retained_capture);
        assert(pending_playback_free == out && pending_capture_free == in);
#ifdef I30_DEVICE_ROUTE_STATUS
        assert(!i30_playback_observation_clear() && playback_lease == WAVE_IDLE);
#endif
        assert(playback_allocated && capture_allocated);
        i30_wave_retry_pending();
        assert(!pending_playback_free && !pending_capture_free);
        assert(!playback_allocated && !capture_allocated);
        assert(playback_lease == WAVE_IDLE && capture_lease == WAVE_IDLE);
#ifdef I30_DEVICE_ROUTE_STATUS
        assert(i30_playback_observation_clear());
#endif
        assert(output.calls[CLOSE] == 1U+(output.fail == CLOSE));
        assert(input.calls[CLOSE] == 1U+(input.fail == CLOSE));
        assert(output.calls[OPEN] == 1 && input.calls[OPEN] == 1);
        assert(output.calls[UNPREPARE] == I30_PLAYBACK_SLOTS+(output.fail == UNPREPARE));
        assert(input.calls[UNPREPARE] == I30_WAVE_SLOTS+(input.fail == UNPREPARE));
    }
}
#endif

static void retry_failed_frees(void)
{
    input = output = (Driver){0};
    I30Playback *out = i30_playback_acquire();
    I30Capture *in = i30_capture_acquire();
    assert(out && in);
    fail_out_free = 3;
    fail_in_free = 2;
    assert(i30_playback_release(out) == MMSYSERR_ERROR);
    assert(!retained_playback && pending_playback_free == out && playback_allocated);
    assert(i30_playback_release(out) == MMSYSERR_INVALHANDLE);
    assert(i30_capture_release(in) == MMSYSERR_ERROR);
    assert(!retained_capture && pending_capture_free == in && capture_allocated);
    assert(i30_capture_release(in) == MMSYSERR_INVALHANDLE);
    /* Poison both retired objects. Reopening or resetting either is wrong. */
    memset(out, 0xa5, sizeof(*out));
    memset(in, 0xa5, sizeof(*in));
    i30_wave_retry_pending();
    assert(playback_allocated && capture_allocated && fail_out_free == 1 && !fail_in_free);
    assert(!i30_playback_acquire() && !fail_out_free);
    assert(output.calls[OPEN] == 1 && output.calls[CLOSE] == 1);
    in = i30_capture_acquire();
    assert(in && input.calls[OPEN] == 2 && input.calls[CLOSE] == 1);
    i30_wave_retry_pending();
    assert(!playback_allocated && !pending_playback_free && input.live);
    assert(i30_capture_release(in) == 0 && !capture_allocated);
    assert(input.calls[RESET] == 2 && output.calls[RESET] == 1);
    /* The same failure after an unsuccessful open has no driver lease. */
    input = output = (Driver){0};
    input.fail_call = output.fail_call = 1;
    fail_in_free = fail_out_free = 1;
    assert(!i30_playback_acquire() && !i30_capture_acquire());
    assert(playback_allocated && capture_allocated);
    i30_wave_retry_pending();
    assert(!playback_allocated && !capture_allocated);
    assert(!input.calls[CLOSE] && !output.calls[CLOSE]);
    assert(!pending_playback_free && !pending_capture_free);
}
#endif

#ifdef I30_WAVE_ARM_TEST
int exercise(void)
#else
int main(void)
#endif
{
    assert(i30_playback_query(WAVE_MAPPER) == MMSYSERR_NOERROR);
    reject117 = 1;
    assert(i30_playback_query(WAVE_MAPPER) == MMSYSERR_INVALPARAM);
#ifdef OASIS_CLOSED117
    assert(i30_playback_query(0) == MMSYSERR_INVALPARAM);
    assert(i30_external_only117(0) && !i30_external_only117(1) && !i30_external_only117(-1));
#endif
    assert(query117 == 2 && !output.live && !output.calls[OPEN]);
    reject117 = 0;
    playback_rechecks_lease();
    playback_waits_for_done();
#ifdef OASIS_PC_PACKET196
    exact_packet_lengths();
#endif
    playback_stereo_isolation();
    playback_disconnect(RESET, 1);
    playback_disconnect(UNPREPARE, 2);
#ifdef OASIS_PLAYBACK_FOUR
    playback_disconnect(UNPREPARE, 4);
#ifdef OASIS_DEEP121
    playback_disconnect(UNPREPARE, 8);
#ifdef OASIS_NINE135
    playback_disconnect(UNPREPARE, 9);
    assert(I30_WAVE_SLOTS == 3 && I30_PLAYBACK_SLOTS == 9);
#elif defined(OASIS_QUEUE132)
    playback_disconnect(UNPREPARE, 10);
    assert(I30_WAVE_SLOTS == 3 && I30_PLAYBACK_SLOTS == 10);
#else
    assert(I30_WAVE_SLOTS == 3 && I30_PLAYBACK_SLOTS == 8);
#endif
#else
    assert(I30_WAVE_SLOTS == 3 && I30_PLAYBACK_SLOTS == 4);
#endif
#endif
    playback_disconnect(CLOSE, 1);
    capture_start_failure(PREPARE, 2);
    capture_start_failure(QUEUE, 2);
    capture_start_failure(START, 1);
    capture_waits_for_ownership();

    capture_disconnect(RESET, 1);
    capture_disconnect(UNPREPARE, 2);
    capture_disconnect(CLOSE, 1);
    retry_without_acquiring();
#ifdef I30_WAVE_ARM_TEST
    mixed_playback_keeps_driver_owned_slots();
#ifdef I30_DEVICE_BUILD
    retry_failed_frees();
#ifdef OASIS_WAVE_SOAK158
    paired_disconnect_soak();
#endif
#endif
#endif

    output = (Driver){0};
    output.fail_call = 1; /* Driver returns a non-null output even on failed open. */
    assert(!i30_playback_acquire() && !output.calls[CLOSE]);
    output.fail_call = 0;
    for (unsigned reconnect = 0; reconnect < 12; ++reconnect) {
        I30Playback *player = i30_playback_acquire();
        assert(player && !i30_playback_release(player) && !output.live);
    }
#ifndef I30_WAVE_ARM_TEST
    puts("Wave ownership scenarios passed");
#endif
    return 0;
}
