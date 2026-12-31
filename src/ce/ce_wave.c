#include "ce_wave.h"

#ifdef I30_CE_WAVE_NATIVE
#define I30_WAVE_DATA __attribute__((section(".data")))
typedef int32_t WaveLock;
int32_t InterlockedCompareExchange(volatile int32_t *, int32_t, int32_t);
int32_t InterlockedExchange(volatile int32_t *, int32_t);
void *LocalAlloc(uint32_t, uint32_t);
void *LocalFree(void *);
#define LMEM_FIXED 0U
#define LMEM_ZEROINIT 0x40U
#else
#define I30_WAVE_DATA
typedef LONG WaveLock;
#endif

/* Product builds use the ownership checks independently of the closed
 * guidance experiment. Keep historical PC layout comparisons unchanged. */
#if defined(I30_DEVICE_BUILD) && !defined(OASIS_LEASE141)
#define OASIS_LEASE141 1
#endif

/* Reserve both acquisition and cleanup before touching a retained pointer.
 * Only a completed acquisition can be released by a caller. */
#ifdef OASIS_LEASE141
enum { WAVE_IDLE = 0, WAVE_OWNED = 1, WAVE_TRANSITION = 2 };
#else
/* Keep the pinned, two-state reference builds for layout comparisons. */
enum { WAVE_IDLE = 0, WAVE_TRANSITION = 1 };
#endif

/* Driver-owned buffers must outlive the projection stack and USB session. */
static I30_WAVE_DATA I30Playback *retained_playback = NULL;
static I30_WAVE_DATA volatile WaveLock playback_lease = 0;
#ifdef I30_CE_WAVE_HAS_CAPTURE
static I30_WAVE_DATA I30Capture *retained_capture = NULL;
static I30_WAVE_DATA volatile WaveLock capture_lease = 0;
#endif

#ifdef I30_DEVICE_BUILD
/* The driver is already closed. Keep the handle solely for LocalFree
 * retry under the corresponding transition lock. Never inspect the block
 * or allocate a successor while the heap still refuses the old one. */
static I30_WAVE_DATA void *pending_playback_free = NULL;
#ifdef I30_CE_WAVE_HAS_CAPTURE
static I30_WAVE_DATA void *pending_capture_free = NULL;
#endif

static int free_closed_block(void **pending)
{
    if (*pending && LocalFree(*pending))
        return 0;
    *pending = NULL;
    return 1;
}
#endif

static void pcm_format(WAVEFORMATEX *fmt, DWORD rate, WORD channels)
{
    fmt->wFormatTag = WAVE_FORMAT_PCM;
    fmt->nChannels = channels;
    fmt->nSamplesPerSec = rate;
    fmt->nBlockAlign = channels * 2;
    fmt->nAvgBytesPerSec = rate * fmt->nBlockAlign;
    fmt->wBitsPerSample = 16;
    fmt->cbSize = 0;
}

/* .061 SAFPlayer requests output 1. Only the closed guidance fixture may
 * try that device. Never redirect default music, capture or other callers. */
#ifdef OASIS_CLOSED117
#if !defined(I30_CE_WAVE_NATIVE) || defined(I30_DEVICE_BUILD) || !defined(OASIS_FUSION58)
#error Dedicated output is restricted to the isolated CE guidance fixture
#endif
#define OASIS_OUTPUT117 1U
int i30_external_only117(int usb)
{
    return usb == 0;
}
#else
#define OASIS_OUTPUT117 WAVE_MAPPER
#endif

MMRESULT i30_playback_query(UINT device)
{
#ifdef OASIS_CLOSED117
    if (device != WAVE_MAPPER) return MMSYSERR_INVALPARAM;
    device = OASIS_OUTPUT117;
#endif
    WAVEFORMATEX fmt;
    pcm_format(&fmt, 48000, 2);
    return waveOutOpen(NULL, device, &fmt, 0, 0, WAVE_FORMAT_QUERY);
}

#ifdef I30_CE_WAVE_HAS_CAPTURE
MMRESULT i30_capture_query(UINT device)
{
    WAVEFORMATEX fmt;
    pcm_format(&fmt, 16000, 1);
    return waveInOpen(NULL, device, &fmt, 0, 0, WAVE_FORMAT_QUERY);
}
#endif

MMRESULT i30_playback_open(I30Playback *out, UINT device, BOOL stock_granted)
{
    WAVEFORMATEX fmt;
    MMRESULT result, cleanup;
    HWAVEOUT handle;
    UINT i;

#ifdef OASIS_PC_RESERVE205
    if (out != retained_playback || !out ||
        (out->capacity != I30_PLAYBACK_SLOTS && out->capacity != I30_GUIDE_SLOTS205))
        return MMSYSERR_INVALPARAM;
#endif
    if (!stock_granted || out->handle)
        return MMSYSERR_ALLOCATED;
    pcm_format(&fmt, 48000, 2);
    result = waveOutOpen(&handle, device, &fmt, 0, 0, CALLBACK_NULL);
    if (result != MMSYSERR_NOERROR)
        return result;
    out->handle = handle;
    out->cursor = out->prepared = out->submitted_mask = 0;
#ifdef OASIS_RECYCLE147
    out->recycled = 0;
#endif
    out->closing = out->reset_done = 0;
    for (i = 0; i < I30_SLOT_COUNT(out); ++i) {
        WAVEHDR *header = &out->slots[i];
        ZeroMemory(header, sizeof(*header));
        header->lpData = (LPSTR)out->data[i];
        header->dwBufferLength = I30_PLAYBACK_BYTES;
#ifdef OASIS_PC_PACKET196
        out->submitted_bytes[i] = I30_PLAYBACK_BYTES;
#endif
        result = waveOutPrepareHeader(out->handle, header, sizeof(*header));
        if (result != MMSYSERR_NOERROR) {
            cleanup = i30_playback_close(out);
            return cleanup == MMSYSERR_NOERROR ? result : cleanup;
        }
        out->prepared |= 1U << i;
    }
    return MMSYSERR_NOERROR;
}

#ifdef I30_CE_WAVE_HAS_CAPTURE
MMRESULT i30_capture_open(I30Capture *in, UINT device, BOOL stock_granted)
{
    WAVEFORMATEX fmt;
    MMRESULT result, cleanup;
    HWAVEIN handle;
    UINT i;

    if (!stock_granted || in->handle)
        return MMSYSERR_ALLOCATED;
    pcm_format(&fmt, 16000, 1);
    result = waveInOpen(&handle, device, &fmt, 0, 0, CALLBACK_NULL);
    if (result != MMSYSERR_NOERROR)
        return result;
    in->handle = handle;
    in->cursor = in->prepared = 0;
    in->closing = in->reset_done = 0;
    for (i = 0; i < I30_WAVE_SLOTS; ++i) {
        WAVEHDR *header = &in->slots[i];
        ZeroMemory(header, sizeof(*header));
        header->lpData = (LPSTR)in->data[i];
        header->dwBufferLength = I30_CAPTURE_BYTES;
        result = waveInPrepareHeader(in->handle, header, sizeof(*header));
        if (result == MMSYSERR_NOERROR) {
            in->prepared |= 1U << i;
            result = waveInAddBuffer(in->handle, header, sizeof(*header));
        }
        if (result != MMSYSERR_NOERROR)
            break;
    }
    if (result == MMSYSERR_NOERROR)
        result = waveInStart(in->handle);
    if (result != MMSYSERR_NOERROR) {
        cleanup = i30_capture_close(in);
        if (cleanup != MMSYSERR_NOERROR)
            return cleanup;
    }
    return result;
}
#endif

/* Single-threaded lease. Re-read the driver's flags on both sides of
 * the copy and the stock ownership callback, including the first use
 * of a prepared header (which need not have WHDR_DONE yet). */
static MMRESULT playback_slot(const I30Playback *out, HWAVEOUT handle, UINT index)
{
    if (!handle || out->handle != handle || out->closing || out->reset_done ||
        index >= I30_SLOT_COUNT(out) || out->cursor != index || !(out->prepared & (1U << index)))
        return MMSYSERR_INVALHANDLE;
    const volatile WAVEHDR *slot = &out->slots[index];
    const DWORD flags = slot->dwFlags;
    /* INQUEUE and DONE need not change in one observation. After the
     * first successful queue require both driver release and completion
     * before touching PCM or transferring this header again. */
    if ((flags & WHDR_INQUEUE) ||
        ((out->submitted_mask & (1U << index)) && !(flags & WHDR_DONE)))
        return WAVERR_STILLPLAYING;
    if (!(flags & WHDR_PREPARED) || slot->lpData != (const char *)out->data[index] ||
#ifdef OASIS_PC_PACKET196
        !out->submitted_bytes[index] || out->submitted_bytes[index] > I30_PLAYBACK_BYTES ||
        out->submitted_bytes[index] % 192U || slot->dwBufferLength != out->submitted_bytes[index])
#else
        slot->dwBufferLength != I30_PLAYBACK_BYTES)
#endif
        return MMSYSERR_INVALPARAM;
    return MMSYSERR_NOERROR;
}

MMRESULT i30_playback_write(I30Playback *out, const BYTE *pcm, DWORD size)
{
    if (!out)
        return MMSYSERR_INVALHANDLE;
    HWAVEOUT handle = out->handle;
    const UINT index = out->cursor;
    MMRESULT result = playback_slot(out, handle, index);
    if (result != MMSYSERR_NOERROR)
        return result;
#ifdef OASIS_PC_PACKET196
    if (!pcm || !size || size > I30_PLAYBACK_BYTES || size % 192U)
#else
    if (!pcm || size != I30_PLAYBACK_BYTES)
#endif
        return MMSYSERR_INVALPARAM;
    WAVEHDR *header = &out->slots[index];
    CopyMemory(out->data[index], pcm, size);
    /* Copy may be preempted by the stock UI. Never queue this slot after
       the owner has gone away. An already queued slot remains driver-owned. */
    if (out->can_submit && !out->can_submit(out->submit_context))
        return MMSYSERR_ALLOCATED;
    result = playback_slot(out, handle, index);
    if (result != MMSYSERR_NOERROR)
        return result;
#ifdef OASIS_PC_PACKET196
    /* The preparation capacity stays fixed. Touch the length only after
     * both ownership checks, and keep it stable throughout driver use. */
    header->dwBufferLength = size;
    out->submitted_bytes[index] = size;
#endif
    result = waveOutWrite(handle, header, sizeof(*header));
    if (result == MMSYSERR_NOERROR) {
#ifdef OASIS_RECYCLE147
        if (out->submitted_mask & (1U << index))
            out->recycled = 1;
#endif
        out->submitted_mask |= 1U << index;
        out->cursor = (index + 1) % I30_SLOT_COUNT(out);
    }
    return result;
}

#ifdef I30_CE_WAVE_HAS_CAPTURE
MMRESULT i30_capture_read(I30Capture *in, BYTE *pcm, DWORD capacity, DWORD *size)
{
    DWORD recorded;
    MMRESULT result;
    if (!size)
        return MMSYSERR_INVALPARAM;
    *size = 0;
    if (!in || !in->handle || in->closing || in->reset_done ||
        in->cursor >= I30_WAVE_SLOTS || !(in->prepared & (1U << in->cursor)))
        return MMSYSERR_INVALHANDLE;
    if (!pcm || capacity < I30_CAPTURE_BYTES)
        return MMSYSERR_INVALPARAM;
    /* Only the capture owner can requeue after DONE and release by the
     * driver. Never consume a descriptor belonging to a different slot. */
    WAVEHDR *header = &in->slots[in->cursor];
    const DWORD flags = ((volatile WAVEHDR *)header)->dwFlags;
    if ((flags & (WHDR_DONE | WHDR_INQUEUE)) != WHDR_DONE)
        return MMSYSERR_NOERROR;
    if (!(flags & WHDR_PREPARED) || header->lpData != (const char *)in->data[in->cursor] ||
        header->dwBufferLength != I30_CAPTURE_BYTES)
        return MMSYSERR_INVALPARAM;
    recorded = header->dwBytesRecorded;
    if (recorded > I30_CAPTURE_BYTES || (recorded & 1))
        return MMSYSERR_ERROR;
    CopyMemory(pcm, header->lpData, recorded);
    result = waveInAddBuffer(in->handle, header, sizeof(*header));
    if (result == MMSYSERR_NOERROR) {
        *size = recorded;
        in->cursor = (in->cursor + 1) % I30_WAVE_SLOTS;
    }
    return result;
}
#endif

MMRESULT i30_playback_close(I30Playback *out)
{
    MMRESULT result;
    UINT i;
    if (!out->handle)
        return MMSYSERR_NOERROR;
    out->closing = 1;
    if (!out->reset_done) {
        result = waveOutReset(out->handle);
        if (result != MMSYSERR_NOERROR)
            return result;
        out->reset_done = 1;
    }
    for (i = 0; i < I30_SLOT_COUNT(out); ++i) {
        if (!(out->prepared & (1U << i)))
            continue;
        result = waveOutUnprepareHeader(out->handle, &out->slots[i], sizeof(WAVEHDR));
        if (result != MMSYSERR_NOERROR)
            return result;
        out->prepared &= ~(1U << i);
    }
    result = waveOutClose(out->handle);
    if (result == MMSYSERR_NOERROR)
        out->handle = NULL;
    return result;
}

#ifdef I30_DEVICE_ROUTE_STATUS
/* The idle lease permits another cleanup attempt. It does not mean that
 * the prior driver's close or heap return succeeded. Publish this bit
 * under the transition lock. Readers never take the lock or inspect a
 * retained driver pointer, and observation never grants focus. */
static I30_WAVE_DATA volatile WaveLock playback_cleanup = 0;
static void playback_idle(void)
{
    InterlockedExchange(&playback_cleanup, retained_playback != NULL || pending_playback_free != NULL);
    InterlockedExchange(&playback_lease, WAVE_IDLE);
}

int i30_playback_observation_clear(void)
{
    return InterlockedCompareExchange(&playback_lease, WAVE_IDLE, WAVE_IDLE) == WAVE_IDLE &&
           !InterlockedCompareExchange(&playback_cleanup, 0, 0);
}
#else
#define playback_idle() InterlockedExchange(&playback_lease, WAVE_IDLE)
#endif

#ifdef OASIS_PC_RESERVE205
static I30Playback *acquire205(UINT count)
#else
I30Playback *i30_playback_acquire(void)
#endif
{
    if (InterlockedCompareExchange(&playback_lease, WAVE_TRANSITION, WAVE_IDLE) != 0)
        return NULL;
#ifdef I30_DEVICE_BUILD
    if (!free_closed_block(&pending_playback_free)) {
        playback_idle();
        return NULL;
    }
#endif
    if (retained_playback && i30_playback_close(retained_playback) != MMSYSERR_NOERROR) {
        playback_idle();
        return NULL;
    }
#ifdef OASIS_PC_RESERVE205
    /* A previous close may have succeeded only on this retry. Do not
     * reuse its allocation across routes or grow it while driver-owned. */
    if (retained_playback && retained_playback->capacity != count) {
        pending_playback_free = retained_playback;
        retained_playback = NULL;
        if (!free_closed_block(&pending_playback_free)) {
            playback_idle();
            return NULL;
        }
    }
    if (!retained_playback) {
        retained_playback = LocalAlloc(LMEM_FIXED | LMEM_ZEROINIT,
                                       sizeof(*retained_playback) + count * I30_PLAYBACK_BYTES);
        if (retained_playback) retained_playback->capacity = count;
    }
#else
    if (!retained_playback)
        retained_playback = LocalAlloc(LMEM_FIXED | LMEM_ZEROINIT, sizeof(*retained_playback));
#endif
    if (retained_playback && i30_playback_open(retained_playback, OASIS_OUTPUT117, 1) == MMSYSERR_NOERROR) {
#ifdef OASIS_LEASE141
        InterlockedExchange(&playback_lease, WAVE_OWNED);
#endif
        return retained_playback;
    }
    if (retained_playback && !retained_playback->handle) {
#ifdef I30_DEVICE_BUILD
#ifdef OASIS_PC_RESERVE205
        /* A refused open must release an untouched, zeroed allocation. */
        retained_playback->capacity = 0;
#endif
        pending_playback_free = retained_playback;
        retained_playback = NULL;
        (void)free_closed_block(&pending_playback_free);
#else
        LocalFree(retained_playback);
        retained_playback = NULL;
#endif
    }
    playback_idle();
    return NULL;
}

#ifdef OASIS_PC_RESERVE205
I30Playback *i30_playback_acquire(void)
{
    return acquire205(I30_PLAYBACK_SLOTS);
}

I30Playback *i30_playback_acquire_guide(void)
{
    return acquire205(I30_GUIDE_SLOTS205);
}
#endif

#ifdef OASIS_LEASE141
static MMRESULT finish_playback_release(I30Playback *out)
#else
MMRESULT i30_playback_release(I30Playback *out)
#endif
{
    MMRESULT result = i30_playback_close(out);
    if (result == MMSYSERR_NOERROR) {
#ifdef I30_DEVICE_BUILD
        pending_playback_free = out;
        retained_playback = NULL;
        if (!free_closed_block(&pending_playback_free))
            result = MMSYSERR_ERROR;
#else
        LocalFree(out);
        retained_playback = NULL;
#endif
    }
    playback_idle();
    return result;
}

#ifdef OASIS_LEASE141
MMRESULT i30_playback_release(I30Playback *out)
{
    if (!out || InterlockedCompareExchange(&playback_lease, WAVE_TRANSITION, WAVE_OWNED) != WAVE_OWNED)
        return MMSYSERR_INVALHANDLE;
    if (out != retained_playback) {
        InterlockedExchange(&playback_lease, WAVE_OWNED);
        return MMSYSERR_INVALHANDLE;
    }
    return finish_playback_release(out);
}
#endif

#ifdef I30_CE_WAVE_HAS_CAPTURE
MMRESULT i30_capture_close(I30Capture *in)
{
    MMRESULT result;
    UINT i;
    if (!in->handle)
        return MMSYSERR_NOERROR;
    in->closing = 1;
    if (!in->reset_done) {
        result = waveInReset(in->handle);
        if (result != MMSYSERR_NOERROR)
            return result;
        in->reset_done = 1;
    }
    for (i = 0; i < I30_WAVE_SLOTS; ++i) {
        if (!(in->prepared & (1U << i)))
            continue;
        result = waveInUnprepareHeader(in->handle, &in->slots[i], sizeof(WAVEHDR));
        if (result != MMSYSERR_NOERROR)
            return result;
        in->prepared &= ~(1U << i);
    }
    result = waveInClose(in->handle);
    if (result == MMSYSERR_NOERROR)
        in->handle = NULL;
    return result;
}

I30Capture *i30_capture_acquire(void)
{
    if (InterlockedCompareExchange(&capture_lease, WAVE_TRANSITION, WAVE_IDLE) != 0)
        return NULL;
#ifdef I30_DEVICE_BUILD
    if (!free_closed_block(&pending_capture_free)) {
        InterlockedExchange(&capture_lease, WAVE_IDLE);
        return NULL;
    }
#endif
    if (retained_capture && i30_capture_close(retained_capture) != MMSYSERR_NOERROR) {
        InterlockedExchange(&capture_lease, WAVE_IDLE);
        return NULL;
    }
    if (!retained_capture)
        retained_capture = LocalAlloc(LMEM_FIXED | LMEM_ZEROINIT, sizeof(*retained_capture));
    if (retained_capture && i30_capture_open(retained_capture, WAVE_MAPPER, 1) == MMSYSERR_NOERROR) {
#ifdef OASIS_LEASE141
        InterlockedExchange(&capture_lease, WAVE_OWNED);
#endif
        return retained_capture;
    }
    if (retained_capture && !retained_capture->handle) {
#ifdef I30_DEVICE_BUILD
        pending_capture_free = retained_capture;
        retained_capture = NULL;
        (void)free_closed_block(&pending_capture_free);
#else
        LocalFree(retained_capture);
        retained_capture = NULL;
#endif
    }
    InterlockedExchange(&capture_lease, WAVE_IDLE);
    return NULL;
}

#ifdef OASIS_LEASE141
static MMRESULT finish_capture_release(I30Capture *in)
#else
MMRESULT i30_capture_release(I30Capture *in)
#endif
{
    MMRESULT result = i30_capture_close(in);
    if (result == MMSYSERR_NOERROR) {
#ifdef I30_DEVICE_BUILD
        pending_capture_free = in;
        retained_capture = NULL;
        if (!free_closed_block(&pending_capture_free))
            result = MMSYSERR_ERROR;
#else
        LocalFree(in);
        retained_capture = NULL;
#endif
    }
    InterlockedExchange(&capture_lease, WAVE_IDLE);
    return result;
}

#ifdef OASIS_LEASE141
MMRESULT i30_capture_release(I30Capture *in)
{
    if (!in || InterlockedCompareExchange(&capture_lease, WAVE_TRANSITION, WAVE_OWNED) != WAVE_OWNED)
        return MMSYSERR_INVALHANDLE;
    if (in != retained_capture) {
        InterlockedExchange(&capture_lease, WAVE_OWNED);
        return MMSYSERR_INVALHANDLE;
    }
    return finish_capture_release(in);
}
#endif
#endif

void i30_wave_retry_pending(void)
{
    /* Take only idle leases, so a different active session keeps its device. */
    if (InterlockedCompareExchange(&playback_lease, WAVE_TRANSITION, WAVE_IDLE) == 0) {
        if (retained_playback)
#ifdef OASIS_LEASE141
            (void)finish_playback_release(retained_playback);
#else
            (void)i30_playback_release(retained_playback);
#endif
        else {
#ifdef I30_DEVICE_BUILD
            (void)free_closed_block(&pending_playback_free);
#endif
            playback_idle();
        }
    }
#ifdef I30_CE_WAVE_HAS_CAPTURE
    if (InterlockedCompareExchange(&capture_lease, WAVE_TRANSITION, WAVE_IDLE) == 0) {
        if (retained_capture)
#ifdef OASIS_LEASE141
            (void)finish_capture_release(retained_capture);
#else
            (void)i30_capture_release(retained_capture);
#endif
        else {
#ifdef I30_DEVICE_BUILD
            (void)free_closed_block(&pending_capture_free);
#endif
            InterlockedExchange(&capture_lease, WAVE_IDLE);
        }
    }
#endif
}
