/* PC-only .061 pilot. After replying to a remote GOODBYE, allow the last
 * submitted header and buffered SAF output to retire. No writes.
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
    /* CE consumes four 20 ms application buffers at 48 kHz. The stock
     * wave layer can already have accepted them while the .061 mixer
     * still has two 2080-frame periods to fill at 44.1 kHz. A filled
     * half then takes another two periods to reach its DMA boundary. */
    enum {
        header_ms = I30_PLAYBACK_BYTES * 1000 / (48000 * 4),
        queue_ms = header_ms * I30_PLAYBACK_SLOTS,
#ifdef OASIS_BUS_TAIL92
        fill_periods = (queue_ms * 44100 + 2080000 - 1) / 2080000,
#else
        fill_periods = 0,
#endif
        tail_ms = ((fill_periods + 2) * 2080 * 1000 + 44099) / 44100,
        limit_ms = queue_ms + tail_ms
    };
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
