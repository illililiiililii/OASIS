#ifndef I30_CE_WAVE_H
#define I30_CE_WAVE_H

#if !defined(I30_CE_WAVE_NATIVE) || defined(I30_CE_WAVE_CAPTURE)
#define I30_CE_WAVE_HAS_CAPTURE 1
#endif

#ifdef I30_CE_WAVE_NATIVE
#include <stdint.h>
#include <string.h>

typedef uint32_t DWORD, UINT, MMRESULT;
typedef uint16_t WORD;
typedef uint8_t BYTE;
typedef int BOOL;
typedef char *LPSTR;
typedef void *HWAVEOUT;
typedef struct {
    uint16_t wFormatTag, nChannels;
    uint32_t nSamplesPerSec, nAvgBytesPerSec;
    uint16_t nBlockAlign, wBitsPerSample, cbSize;
} __attribute__((packed)) WAVEFORMATEX;
typedef struct {
    LPSTR lpData;
    DWORD dwBufferLength, dwBytesRecorded;
    uintptr_t dwUser;
    DWORD dwFlags, dwLoops;
    void *lpNext;
    uintptr_t reserved;
} WAVEHDR;

_Static_assert(sizeof(WAVEFORMATEX) == 18U && sizeof(WAVEHDR) == 32U, "WinCE wave ABI");
#define WAVE_FORMAT_PCM 1U
#define WAVE_FORMAT_QUERY 1U
#define CALLBACK_NULL 0U
#define WAVE_MAPPER ((UINT)-1)
#define MMSYSERR_NOERROR 0U
#define MMSYSERR_ERROR 1U
#define MMSYSERR_ALLOCATED 4U
#define MMSYSERR_INVALHANDLE 5U
#define MMSYSERR_INVALPARAM 11U
#define WHDR_DONE 1U
#define WHDR_PREPARED 2U
#define WHDR_INQUEUE 16U
#define WAVERR_STILLPLAYING 33U
#define ZeroMemory(dest, size) memset((dest), 0, (size))
#define CopyMemory memcpy

MMRESULT waveOutOpen(HWAVEOUT *, UINT, const WAVEFORMATEX *, uintptr_t, uintptr_t, DWORD);
MMRESULT waveOutPrepareHeader(HWAVEOUT, WAVEHDR *, UINT);
MMRESULT waveOutWrite(HWAVEOUT, WAVEHDR *, UINT);
MMRESULT waveOutReset(HWAVEOUT);
MMRESULT waveOutUnprepareHeader(HWAVEOUT, WAVEHDR *, UINT);
MMRESULT waveOutClose(HWAVEOUT);
#ifdef I30_CE_WAVE_CAPTURE
typedef void *HWAVEIN;
MMRESULT waveInOpen(HWAVEIN *, UINT, const WAVEFORMATEX *, uintptr_t, uintptr_t, DWORD);
MMRESULT waveInPrepareHeader(HWAVEIN, WAVEHDR *, UINT);
MMRESULT waveInAddBuffer(HWAVEIN, WAVEHDR *, UINT);
MMRESULT waveInStart(HWAVEIN);
MMRESULT waveInReset(HWAVEIN);
MMRESULT waveInUnprepareHeader(HWAVEIN, WAVEHDR *, UINT);
MMRESULT waveInClose(HWAVEIN);
#endif
#else
#include <windows.h>
#include <mmsystem.h>
#endif

#define I30_WAVE_SLOTS 3
#if defined(OASIS_NINE135) && !defined(OASIS_QUEUE132)
#error Nine slots require the isolated depth comparison
#endif
#if defined(OASIS_QUEUE132) && !defined(OASIS_DEEP121)
#error Queue depth comparison requires the isolated deep playback trial
#endif
#if defined(OASIS_DEEP121)
#if defined(I30_DEVICE_BUILD) || !defined(OASIS_PLAYBACK_FOUR) || !defined(OASIS_FUSION58) || !defined(OASIS_CLOSED117)
#error Extended playback depth requires the private receiver fixture
#endif
#ifdef OASIS_NINE135
#define I30_PLAYBACK_SLOTS 9
#elif defined(OASIS_QUEUE132)
#define I30_PLAYBACK_SLOTS 10
#else
#define I30_PLAYBACK_SLOTS 8
#endif
#elif defined(OASIS_PLAYBACK_FOUR)
#define I30_PLAYBACK_SLOTS 4
#else
#define I30_PLAYBACK_SLOTS I30_WAVE_SLOTS
#endif
#define I30_PLAYBACK_BYTES 3840 /* 48 kHz stereo, 20 ms */
#define I30_CAPTURE_BYTES 640   /* 16 kHz mono, 20 ms */

/* Zero-initialize and retain storage until close succeeds. Call on one thread. */
typedef struct I30Playback {
    HWAVEOUT handle;
    UINT cursor, prepared;
    BOOL closing, reset_done;
#ifdef OASIS_PC_RESERVE205
#if !defined(OASIS_PC_PACKET196) || !defined(I30_DEVICE_BUILD) || I30_PLAYBACK_SLOTS != 4 || defined(OASIS_RING95)
#error Route-sized output requires the isolated four-slot split worker
#endif
#define I30_GUIDE_SLOTS205 16U
    WAVEHDR slots[I30_GUIDE_SLOTS205];
#else
    WAVEHDR slots[I30_PLAYBACK_SLOTS];
    BYTE data[I30_PLAYBACK_SLOTS][I30_PLAYBACK_BYTES];
#endif
    /* Synchronous submit only. Do not leave a borrowed context on a retained lease. */
    BOOL (*can_submit)(void *);
    void *submit_context;
    /* Successful submissions in this open handle's lifetime. */
    UINT submitted_mask;
#ifdef OASIS_PC_PACKET196
#if !defined(OASIS_PC_IDLE191) || !defined(OASIS_PC_SPLIT190) || !defined(OASIS_PC_A010_SW)
#error Fragment playback is restricted to the isolated split receiver
#endif
#ifdef OASIS_PC_RESERVE205
    DWORD submitted_bytes[I30_GUIDE_SLOTS205];
    UINT capacity;
    BYTE data[][I30_PLAYBACK_BYTES];
#else
    DWORD submitted_bytes[I30_PLAYBACK_SLOTS];
#endif
#endif
#ifdef OASIS_RECYCLE147
#if defined(I30_DEVICE_BUILD) || !defined(OASIS_QUEUE132)
#error Recycle observation requires the private serial queue
#endif
    /* Scheduling hint only. Never grants ownership of any slot. */
    UINT recycled;
#endif
} I30Playback;

#ifdef OASIS_PC_RESERVE205
#define I30_SLOT_COUNT(out) ((out)->capacity)
I30Playback *i30_playback_acquire_guide(void);
#else
#define I30_SLOT_COUNT(out) I30_PLAYBACK_SLOTS
#endif

#ifdef I30_CE_WAVE_HAS_CAPTURE
typedef struct I30Capture {
    HWAVEIN handle;
    UINT cursor, prepared;
    BOOL closing, reset_done;
    WAVEHDR slots[I30_WAVE_SLOTS];
    BYTE data[I30_WAVE_SLOTS][I30_CAPTURE_BYTES];
} I30Capture;
#endif

MMRESULT i30_playback_query(UINT device);
MMRESULT i30_playback_open(I30Playback *out, UINT device, BOOL stock_granted);
MMRESULT i30_playback_write(I30Playback *out, const BYTE *pcm, DWORD size);
MMRESULT i30_playback_close(I30Playback *out);
/* One lease per direction. Release ends the caller's lease even when close
 * fails. Acquire and terminal cleanup can retry close before reopening. */
#if defined(I30_DEVICE_ROUTE_STATUS) || defined(OASIS_SW_ROUTE170)
int i30_playback_observation_clear(void);
#endif
I30Playback *i30_playback_acquire(void);
MMRESULT i30_playback_release(I30Playback *out);
void i30_wave_retry_pending(void);
#ifdef I30_CE_WAVE_HAS_CAPTURE
MMRESULT i30_capture_query(UINT device);
MMRESULT i30_capture_open(I30Capture *in, UINT device, BOOL stock_granted);
MMRESULT i30_capture_read(I30Capture *in, BYTE *pcm, DWORD capacity, DWORD *size);
MMRESULT i30_capture_close(I30Capture *in);
I30Capture *i30_capture_acquire(void);
MMRESULT i30_capture_release(I30Capture *in);
#endif

#endif
