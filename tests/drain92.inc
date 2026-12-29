/* PC-only .061 pilot. After replying to a remote GOODBYE, allow the last
 * submitted header and two 2080-frame SAF periods to retire. No writes.
 * WHDR_DONE alone says nothing about delivery to the output controller.
 * The independent SDMA byte comparison is still mandatory. */
static void drain92(Projection *v)
{
    I30Playback *out=v->audio_output;
    if (!out || !out->handle || out->closing || !v->usb_audio ||
        v->goodbye_sent || v->close_pending || v->audio_state!=CONFIGURED ||
        v->guidance_state==STREAMING || v->granted_focus!=PROJECTED ||
        v->requested_focus!=PROJECTED || !v->local_exit)
        return;
    unsigned index=(out->cursor+I30_PLAYBACK_SLOTS-1U)%I30_PLAYBACK_SLOTS;
    volatile WAVEHDR *last=&out->slots[index];
    if (!(last->dwFlags & (WHDR_INQUEUE|WHDR_DONE)))
        return;
    enum { tail_ms=(2*2080*1000+44099)/44100, limit_ms=20*I30_PLAYBACK_SLOTS+tail_ms };
    DWORD begin=GetTickCount(), retired=limit_ms;
    while (still_owns_playback(v) && WaitForSingleObject(v->local_exit,0)==CE_WAIT_TIMEOUT) {
        DWORD elapsed=GetTickCount()-begin;
        if (elapsed>=limit_ms)
            break;
        if ((last->dwFlags & (WHDR_INQUEUE|WHDR_DONE))==WHDR_DONE) {
            if (retired==limit_ms)
                retired=elapsed;
            if (elapsed-retired>=tail_ms)
                break;
        }
        Sleep(3);
    }
}
