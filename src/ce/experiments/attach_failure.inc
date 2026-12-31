/* Failure and Ready are manual-reset. Only the listener may consume them. A new
 * accessory must not overtake the previous result with Version/Media.
 * Charge the wait to the original version deadline, including event open
 * and close. Never start a new budget or publish on a cancelled session. */
static int notice_consumed(const UsbLink *link, const CE_WCHAR *name)
{
    CE_HANDLE event = session_event(name);
    if (!event)
        return 0;
    int clear = 0;
    for (unsigned i = 0; i <= USB_VERSION_MS / 10U && transfer_allowed(link); ++i) {
        uint32_t state = WaitForSingleObject(event, 0);
        if (state == WAIT_TIMEOUT) {
            clear = 1;
            break;
        }
        uint32_t elapsed = GetTickCount() - link->start;
        if (state != 0 || elapsed >= link->timeout)
            break;
        uint32_t left = link->timeout - elapsed;
        if (WaitForSingleObject(link->stop, left < 10U ? left : 10U) != WAIT_TIMEOUT)
            break;
    }
    return CloseHandle(event) && clear && transfer_allowed(link);
}

static int prior_result_consumed(const UsbLink *link)
{
    return notice_consumed(link, I30_AA_FAILURE) && notice_consumed(link, I30_AA_READY);
}
