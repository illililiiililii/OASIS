/* Mock WinMM ownership and retry. The ARM fixture includes the WinCE backend. */
#ifdef I30_WAVE_ARM_TEST
#define I30_CE_WAVE_NATIVE 1
#define I30_CE_WAVE_CAPTURE 1
#include "../src/ce/ce_wave.c"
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
    WAVEHDR *slots[I30_WAVE_SLOTS];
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
        playback_allocated = 0;
    } else {
        assert(storage == &capture_storage && capture_allocated && !input.live);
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
    for (unsigned i = 0; i < I30_WAVE_SLOTS; ++i) {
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
        for (unsigned i = 0; i < I30_WAVE_SLOTS; ++i)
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
    for (unsigned i = 0; i < I30_WAVE_SLOTS; ++i) {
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
    for (unsigned i = 0; i < I30_WAVE_SLOTS; ++i)
        assert(!driver->slots[i]);
    MMRESULT result = request(driver, CLOSE);
    if (!result)
        driver->live = FALSE;
    return result;
}

MMRESULT WINAPI waveOutOpen(LPHWAVEOUT handle, UINT device, LPCWAVEFORMATEX fmt,
                            DWORD_PTR callback, DWORD_PTR context, DWORD flags)
{
    assert(fmt->nSamplesPerSec == 48000 && fmt->nChannels == 2);
    *handle = (HWAVEOUT)&output;
    return open_wave(&output);
}

MMRESULT WINAPI waveInOpen(LPHWAVEIN handle, UINT device, LPCWAVEFORMATEX fmt,
                           DWORD_PTR callback, DWORD_PTR context, DWORD flags)
{
    assert(fmt->nSamplesPerSec == 16000 && fmt->nChannels == 1);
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

static void playback_disconnect(Step failure, unsigned call)
{
    output = (Driver){0};
    I30Playback *player = i30_playback_acquire();
    const BYTE block[I30_PLAYBACK_BYTES] = {17};
    assert(player && !i30_playback_acquire());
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
    assert(output.calls[OPEN] == 2 && player->prepared == 7);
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
    input.fail = CLOSE;
    input.fail_call = 1;
    assert(i30_capture_release(in) == WAVERR_STILLPLAYING);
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
int exercise(void)
#else
int main(void)
#endif
{
    playback_disconnect(RESET, 1);
    playback_disconnect(UNPREPARE, 2);
    playback_disconnect(CLOSE, 1);
    capture_start_failure(PREPARE, 2);
    capture_start_failure(QUEUE, 2);
    capture_start_failure(START, 1);
    capture_waits_for_ownership();

    capture_disconnect(RESET, 1);
    capture_disconnect(UNPREPARE, 2);
    capture_disconnect(CLOSE, 1);
    retry_without_acquiring();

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
