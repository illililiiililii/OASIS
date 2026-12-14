/* Reproduce overlap between the retiring USB callback and the new listener.
 * Compile the actual listener helper for ARM. No registry or USB device. */
#include "../src/ce/ce_aa_usb_session.c"

#define CANCEL ((CE_HANDLE)1)
#define GATE ((CE_HANDLE)2)
static unsigned mode, creates, closes, sleeps, held, bad, exists;
enum { CLEAN, LIVE, DRAIN, STUCK, CANCEL_DURING, CANCEL_BEFORE, COMPETITOR,
       INVALID_WAIT, CREATE_FAILED, CLOSE_FAILED };

CE_HANDLE CreateEventW(void *sa, int manual, int initial, const CE_WCHAR *name)
{
    const CE_WCHAR *expected = I30_AA_GATE;
    if (sa || !manual || initial || held)
        bad = 1;
    while (*expected && *expected == *name) ++expected, ++name;
    if (*expected != *name) bad = 1;
    ++creates;
    if (mode == CREATE_FAILED) return 0;
    held = 1;
    exists = mode != CLEAN && !(mode == DRAIN && sleeps >= 3);
    return GATE;
}

uint32_t GetLastError(void)
{
    return exists ? WIN_ALREADY_EXISTS : 0;
}

uint32_t WaitForSingleObject(CE_HANDLE event, uint32_t ms)
{
    if (event == CANCEL) {
        if (held || (ms && ms != 25)) bad = 1;
        if (ms) ++sleeps;
        if (mode == CANCEL_BEFORE || (mode == CANCEL_DURING && ms))
            return 0;
        return WIN_WAIT_TIMEOUT;
    }
    if (event != GATE || !held || ms) bad = 1;
    if (mode == INVALID_WAIT) return UINT32_MAX;
    return mode == LIVE || (mode == COMPETITOR && sleeps) ? WIN_WAIT_TIMEOUT : 0;
}

int CloseHandle(CE_HANDLE event)
{
    if (event != GATE || !held) bad = 1;
    ++closes;
    held = 0;
    return mode != CLOSE_FAILED;
}

int exercise(void)
{
    const unsigned expect[][4] = {
        /* creates, closes, timed waits, acquired */
        {1,0,0,1}, {1,1,0,0}, {4,3,3,1}, {41,41,40,0}, {1,1,1,0},
        {0,0,0,0}, {2,2,1,0}, {1,1,0,0}, {1,0,0,0}, {1,1,0,0}
    };
    for (mode = 0; mode < sizeof(expect)/sizeof(*expect); ++mode) {
        creates = closes = sleeps = held = bad = 0;
        CE_HANDLE acquired = projection_gate(CANCEL);
        if (bad || creates != expect[mode][0] || closes != expect[mode][1] ||
            sleeps != expect[mode][2] || held != expect[mode][3] ||
            acquired != (held ? GATE : 0)) return mode + 1;
        if (held) CloseHandle(acquired);
    }
    return 0;
}
