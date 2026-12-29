/* Private ARM test of the decision paths. No Windows or USB calls. */
#define I30_CE_WAVE_NATIVE 1
#define OASIS_PLAYBACK_FOUR 1
#include "ce_wave.h"

enum { PROJECTED=1, CONFIGURED=2, STREAMING=3, CE_WAIT_TIMEOUT=258 };
typedef struct {
    I30Playback *audio_output;
    unsigned usb_audio,goodbye_sent,close_pending,audio_state,guidance_state;
    unsigned granted_focus,requested_focus,local_exit,owns;
} Projection;

typedef struct {
    DWORD ticks, elapsed, completed, aborted, loss, bad_event, overrun;
    WAVEHDR *header;
} Clock;
static Clock *const timer=(Clock *)0x20000;

static DWORD GetTickCount(void) { return timer->ticks+timer->elapsed; }
static int still_owns_playback(Projection *v) {return v->owns && timer->elapsed<timer->loss;}
static unsigned WaitForSingleObject(unsigned event, unsigned delay)
{
    if (timer->bad_event || !event || delay) return ~0U;
    return timer->elapsed>=timer->aborted ? 0U : CE_WAIT_TIMEOUT;
}
static void Sleep(DWORD delay)
{
    if (delay!=3 || timer->elapsed>270) {
        timer->overrun=1;
        timer->loss=0;
    }
    timer->elapsed+=delay;
    if (timer->elapsed>=timer->completed)
        timer->header->dwFlags=WHDR_PREPARED|WHDR_DONE;
}
#include "drain92.inc"

__attribute__((section(".text.startup"))) unsigned trial(unsigned mode, unsigned cursor)
{
    Projection *v=(Projection *)0x21000;
    I30Playback *out=(I30Playback *)0x22000;
    v->audio_output=out;
    out->handle=out;
    out->cursor=cursor;
    out->prepared=15;
    WAVEHDR *last=&out->slots[(cursor+3U)%4U];
    timer->header=last;
    last->dwFlags=WHDR_PREPARED|WHDR_INQUEUE;
    v->audio_state=v->guidance_state=CONFIGURED;
    v->usb_audio=v->local_exit=v->owns=1;
    v->granted_focus=v->requested_focus=PROJECTED;
    switch (mode) {
    case 1: v->audio_output=0; break;
    case 2: out->handle=0; break;
    case 3: out->closing=1; break;
    case 4: v->usb_audio=0; break;
    case 5: v->goodbye_sent=1; break;
    case 6: v->close_pending=1; break;
    case 7: v->audio_state=STREAMING; break;
    case 8: v->guidance_state=STREAMING; break;
    case 9: v->granted_focus=0; break;
    case 10: v->requested_focus=0; break;
    case 11: v->local_exit=0; break;
    case 12: v->owns=0; break;
    case 13: last->dwFlags=WHDR_PREPARED; break;
    case 14: timer->bad_event=1; break;
    case 15: last->dwFlags=WHDR_DONE|WHDR_PREPARED; break;
    }
    drain92(v);
    return timer->overrun ? ~0U : timer->elapsed;
}
