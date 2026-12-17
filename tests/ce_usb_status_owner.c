/* Exercise the actual gate admission and status publication helpers against
 * named events whose lifetime ends with the last reference. */
#include "../src/ce/ce_aa_usb_session.c"
#include "../src/ce/ce_aa_usb_client.c"

#define CANCEL ((CE_HANDLE)1)
#define GATE ((CE_HANDLE)2)
#define FAILURE ((CE_HANDLE)3)
#define READY ((CE_HANDLE)4)

static unsigned gate_refs, failure_refs, gate_set, failure_set, last_error;
static unsigned failure_signals, callback_windows, invalid;
static unsigned ready_refs, ready_set, ready_signals;
static unsigned restart_during_failure, restart_waits, restart_acquired;
static CE_HANDLE fail_close_once;
enum ReadyWindow { NO_RACE, READY_MISSING, READY_SET_FAILS, STOP_BEFORE_READY_SET, STOP_DURING_READY_SET };
static enum ReadyWindow ready_window;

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
    if (event_name(name, I30_AA_READY)) {
        if (ready_window == READY_MISSING)
            return 0;
        last_error = ready_refs ? WIN_ALREADY_EXISTS : 0;
        ++ready_refs;
        return READY;
    }
    ++invalid;
    return 0;
}

uint32_t GetLastError(void) { return last_error; }

int CloseHandle(CE_HANDLE event)
{
    if (fail_close_once && event == fail_close_once) {
        fail_close_once = 0;
        return 0; /* Model a failed close that leaves the reference alive. */
    }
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
    if (event == READY && ready_refs) {
        if (!--ready_refs)
            ready_set = 0;
        return 1;
    }
    ++invalid;
    return 0;
}

int EventModify(CE_HANDLE event, uint32_t action)
{
    if (event == READY && ready_refs && action == 3) {
        ++ready_signals;
        if (ready_window == STOP_DURING_READY_SET)
            gate_set = 1;
        if (ready_window == READY_SET_FAILS)
            return 0;
        ready_set = 1;
        return 1;
    }
    if (event != FAILURE || !failure_refs || action != 3) {
        ++invalid;
        return 0;
    }
    if (restart_during_failure)
        restart_acquired = projection_gate(CANCEL) != 0;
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
    if (event == CANCEL && ms == 25 && restart_during_failure && gate_refs && gate_set) {
        ++restart_waits;
        return WIN_WAIT_TIMEOUT;
    }
    if (event == CANCEL && ms == 25 && gate_refs == 1 && gate_set && !callback_windows) {
        ++callback_windows;
        /* The pending callback publishes before closing its last Gate handle.
         * The earlier listener may still hold its status event, or have left. */
        signal_status(I30_AA_FAILURE);
        if (failure_refs)
            CloseHandle(FAILURE);
        if (ready_refs)
            CloseHandle(READY);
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

static int verify_ready(enum ReadyWindow window)
{
    gate_refs = 1;
    ready_refs = window != READY_MISSING;
    ready_window = window;
    gate_set = window == STOP_BEFORE_READY_SET;
    ready_set = ready_signals = 0;
    failure_refs = failure_set = failure_signals = callback_windows = invalid = 0;

    /* The caller checked Gate before invoking SetEvent. Model cancellation
     * inside that invocation and confirm a late Ready can still be signaled. */
    enum StatusPublication expected = STATUS_FAILED;
    if (window == STOP_BEFORE_READY_SET)
        expected = STATUS_CANCELLED;
    else if (window == STOP_DURING_READY_SET)
        expected = STATUS_PUBLISHED;
    if (signal_status_while_running(I30_AA_READY, GATE) != expected ||
        ready_refs != (window != READY_MISSING) ||
        ready_signals != (window == READY_SET_FAILS || window == STOP_DURING_READY_SET) ||
        ready_set != (window == STOP_DURING_READY_SET) || gate_set != (window >= STOP_BEFORE_READY_SET))
        return 0;

    if (window == STOP_DURING_READY_SET) {
        if (projection_gate(CANCEL) != GATE || callback_windows != 1 || gate_set || ready_refs || ready_set)
            return 0;
        ready_window = NO_RACE;
        CE_HANDLE ready = new_event(I30_AA_READY);
        if (ready != READY || ready_set || !CloseHandle(ready))
            return 0;
    } else if (ready_refs && !CloseHandle(READY)) {
        return 0;
    }
    return CloseHandle(GATE) && !invalid && !gate_refs && !ready_refs;
}

static int verify_cancelled_ready_failure(unsigned old_listener_has_failure)
{
    /* The callback still owns the signaled Gate. If the old listener still
     * owns Failure, it also has not closed its own Gate reference. */
    gate_refs = 1 + old_listener_has_failure;
    gate_set = 1;
    ready_window = NO_RACE;
    ready_refs = ready_set = ready_signals = 0;
    failure_refs = old_listener_has_failure;
    failure_set = failure_signals = callback_windows = invalid = 0;
    restart_waits = restart_acquired = 0;

    if (signal_status_while_running(I30_AA_READY, GATE) != STATUS_CANCELLED)
        return 0;
    restart_during_failure = 1;
    if (projection_gate(CANCEL))
        return 0;
    signal_status(I30_AA_FAILURE); /* USBDeviceAttach's fallback while it still holds Gate. */
    restart_during_failure = 0;
    if (gate_refs != 1 + old_listener_has_failure || failure_refs != old_listener_has_failure ||
        failure_set != old_listener_has_failure || failure_signals != old_listener_has_failure ||
        restart_acquired || restart_waits != 40 * (1 + old_listener_has_failure))
        return 0;
    if (old_listener_has_failure && (!CloseHandle(FAILURE) || !CloseHandle(GATE)))
        return 0;
    if (!CloseHandle(GATE) || projection_gate(CANCEL) != GATE || gate_set)
        return 0;

    CE_HANDLE failure = new_event(I30_AA_FAILURE);
    if (failure != FAILURE || failure_set)
        return 0;
    signal_status(I30_AA_FAILURE);
    return failure_set && failure_signals == old_listener_has_failure + 1 &&
           CloseHandle(failure) && CloseHandle(GATE) && !invalid && !gate_refs && !failure_refs;
}

static int verify_retained_gate_after_failed_close(unsigned stopped)
{
    gate_refs = 1;
    gate_set = stopped;
    failure_refs = failure_set = invalid = restart_waits = 0;
    fail_close_once = GATE;
    if (CloseHandle(GATE) || gate_refs != 1)
        return 0;

    restart_during_failure = 1;
    CE_HANDLE acquired = projection_gate(CANCEL);
    restart_during_failure = 0;
    if (acquired || restart_waits != (stopped ? 40 : 0) || gate_refs != 1 || gate_set != stopped)
        return 0;

    /* Model eventual removal of the retained reference, independently of the failed close. */
    if (!CloseHandle(GATE) || projection_gate(CANCEL) != GATE || gate_set)
        return 0;
    CE_HANDLE failure = new_event(I30_AA_FAILURE);
    return failure == FAILURE && !failure_set && CloseHandle(failure) && CloseHandle(GATE) &&
           !invalid && !gate_refs && !failure_refs;
}

static int verify_retained_failure_after_failed_close(unsigned reject_close_fails)
{
    gate_set = gate_refs = failure_set = failure_refs = 1;
    invalid = failure_signals = 0;
    fail_close_once = FAILURE;
    if (CloseHandle(FAILURE) || !CloseHandle(GATE) || gate_refs ||
        failure_refs != 1 || !failure_set || projection_gate(CANCEL) != GATE)
        return 0;

    fail_close_once = reject_close_fails ? FAILURE : 0;
    if (new_event(I30_AA_FAILURE) || !failure_set || failure_refs != 1 + reject_close_fails ||
        failure_signals || !CloseHandle(GATE))
        return 0;

    /* The next listener can admit only a genuinely new status object. */
    if (reject_close_fails && !CloseHandle(FAILURE))
        return 0;
    if (!CloseHandle(FAILURE) || projection_gate(CANCEL) != GATE)
        return 0;
    CE_HANDLE failure = new_event(I30_AA_FAILURE);
    return failure == FAILURE && !failure_set && CloseHandle(failure) && CloseHandle(GATE) &&
           !invalid && !gate_refs && !failure_refs;
}

int exercise(void)
{
    return !verify(0) || !verify(1) || !verify_ready(READY_MISSING) ||
           !verify_ready(READY_SET_FAILS) || !verify_ready(STOP_BEFORE_READY_SET) ||
           !verify_ready(STOP_DURING_READY_SET) || !verify_cancelled_ready_failure(0) ||
           !verify_cancelled_ready_failure(1) || !verify_retained_gate_after_failed_close(0) ||
           !verify_retained_gate_after_failed_close(1) ||
           !verify_retained_failure_after_failed_close(0) || !verify_retained_failure_after_failed_close(1);
}
