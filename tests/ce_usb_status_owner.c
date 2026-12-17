/* Exercise the actual gate admission and status publication helpers against
 * named events whose lifetime ends with the last reference. */
#include "../src/ce/ce_aa_usb_session.c"
#include "../src/ce/ce_aa_usb_client.c"

#define CANCEL ((CE_HANDLE)1)
#define GATE ((CE_HANDLE)2)
#define FAILURE ((CE_HANDLE)3)

static unsigned gate_refs, failure_refs, gate_set, failure_set, last_error;
static unsigned failure_signals, callback_windows, invalid;

static int event_name(const CE_WCHAR *a, const CE_WCHAR *b)
{
    while (*a && *a == *b) {
        ++a;
        ++b;
    }
    return *a == *b;
}

CE_HANDLE CreateEventW(void *security, int manual, int initial, const CE_WCHAR *name)
{
    if (security || !manual || initial)
        ++invalid;
    if (event_name(name, I30_AA_GATE)) {
        last_error = gate_refs ? WIN_ALREADY_EXISTS : 0;
        ++gate_refs;
        return GATE;
    }
    if (event_name(name, I30_AA_FAILURE)) {
        last_error = failure_refs ? WIN_ALREADY_EXISTS : 0;
        ++failure_refs;
        return FAILURE;
    }
    ++invalid;
    return 0;
}

uint32_t GetLastError(void) { return last_error; }

int CloseHandle(CE_HANDLE event)
{
    if (event == GATE && gate_refs) {
        if (!--gate_refs)
            gate_set = 0;
        return 1;
    }
    if (event == FAILURE && failure_refs) {
        if (!--failure_refs)
            failure_set = 0;
        return 1;
    }
    ++invalid;
    return 0;
}

int EventModify(CE_HANDLE event, uint32_t action)
{
    if (event != FAILURE || !failure_refs || action != 3) {
        ++invalid;
        return 0;
    }
    failure_set = 1;
    ++failure_signals;
    return 1;
}

uint32_t WaitForSingleObject(CE_HANDLE event, uint32_t ms)
{
    if (event == GATE && gate_refs && !ms)
        return gate_set ? 0 : WIN_WAIT_TIMEOUT;
    if (event == CANCEL && !ms)
        return WIN_WAIT_TIMEOUT;
    if (event == CANCEL && ms == 25 && gate_refs == 1 && gate_set && !callback_windows) {
        ++callback_windows;
        /* The pending callback publishes before closing its last Gate handle.
         * The earlier listener may still hold its status event, or have left. */
        signal_status(I30_AA_FAILURE);
        if (failure_refs)
            CloseHandle(FAILURE);
        CloseHandle(GATE);
        return WIN_WAIT_TIMEOUT;
    }
    ++invalid;
    return UINT32_MAX;
}

static int verify(unsigned retiring_status_exists)
{
    gate_refs = gate_set = 1;
    failure_refs = retiring_status_exists;
    failure_set = failure_signals = callback_windows = invalid = 0;

    CE_HANDLE gate = projection_gate(CANCEL);
    if (gate != GATE || gate_refs != 1 || gate_set || callback_windows != 1 || failure_refs ||
        failure_signals != retiring_status_exists)
        return 0;
    CE_HANDLE failure = new_event(I30_AA_FAILURE);
    if (failure != FAILURE || failure_set)
        return 0;

    /* A genuine failure from the new listener must still wake its waiter. */
    signal_status(I30_AA_FAILURE);
    if (!failure_set || failure_refs != 1 || failure_signals != retiring_status_exists + 1)
        return 0;
    return CloseHandle(failure) && CloseHandle(gate) && !invalid && !gate_refs && !failure_refs;
}

int exercise(void)
{
    return !verify(0) || !verify(1);
}
