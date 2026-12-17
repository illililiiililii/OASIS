/* ARM event-order test only. No device, registry, TLS or guest is involved. */
#include "../src/ce/ce_aa_usb_session.c"

#define COUNT(a) (sizeof(a) / sizeof((a)[0]))
#define FAILED_ATTACH PROJECTION_SWITCH, PROJECTION_VERSION, PROJECTION_AUTH_FAILED, PROJECTION_READY
#define FAILED_STATUS I30_USB_CONNECTING, I30_USB_AUTHENTICATING, I30_USB_AUTH_FAILED
static const unsigned signals[] = {
    FAILED_ATTACH, FAILED_ATTACH, FAILED_ATTACH, FAILED_ATTACH,
    PROJECTION_SWITCH, PROJECTION_VERSION, PROJECTION_APPROVAL, PROJECTION_READY,
    PROJECTION_SWITCH, PROJECTION_VERSION, PROJECTION_MEDIA, PROJECTION_READY,
    PROJECTION_CANCEL
};
static const enum I30UsbProjectionStatus expected[] = {
    I30_USB_WAITING, FAILED_STATUS, FAILED_STATUS, FAILED_STATUS, FAILED_STATUS,
    I30_USB_CONNECTING, I30_USB_AUTHENTICATING, I30_USB_APPROVAL,
    I30_USB_CONNECTING, I30_USB_AUTHENTICATING, I30_USB_MEDIA, I30_USB_RECONNECT
};
static CE_HANDLE handles[PROJECTION_SIGNAL_COUNT];
static unsigned consumed, resets, statuses, wrong;
enum CancelPoint { NO_CANCEL, AFTER_WAIT, DURING_RESET, AFTER_LAST_CHECK };
static enum CancelPoint cancel_point;
static unsigned late_signal, wait_result, injected_result;

uint32_t WaitForSingleObject(CE_HANDLE handle, uint32_t timeout)
{
    if (handle != handles[PROJECTION_CANCEL] || timeout)
        wrong = 1;
    const uint32_t sampled = wait_result;
    if (cancel_point == AFTER_LAST_CHECK && resets == 1 && sampled == WIN_WAIT_TIMEOUT)
        wait_result = 0;
    return sampled;
}

uint32_t WaitForMultipleObjects(uint32_t n, const CE_HANDLE *events, int all, uint32_t timeout)
{
    if (n != COUNT(handles) || events != handles || all || timeout != 0xffffffffU ||
        consumed >= COUNT(signals) || consumed != resets) {
        wrong = 1;
        return PROJECTION_CANCEL;
    }
    if (cancel_point) {
        if (consumed++)
            return PROJECTION_CANCEL;
        if (cancel_point == AFTER_WAIT)
            wait_result = injected_result;
        return late_signal;
    }
    return signals[consumed++];
}

int EventModify(CE_HANDLE event, uint32_t action)
{
    if (resets >= consumed || action != 2U)
        return 0;
    unsigned expected_signal = cancel_point ? late_signal : signals[resets];
    if (event != handles[expected_signal])
        return 0;
    ++resets;
    if (cancel_point == DURING_RESET)
        wait_result = injected_result;
    return 1;
}

static void report(void *context, enum I30UsbProjectionStatus status)
{
    (void)context;
    if (cancel_point) {
        enum I30UsbProjectionStatus wanted = I30_USB_WAITING;
        if (statuses++) {
            wanted = I30_USB_UNAVAILABLE;
            if (cancel_point == AFTER_LAST_CHECK) {
                if (wait_result != 0)
                    wrong = 1;
                wanted = late_signal == PROJECTION_READY ? I30_USB_RECONNECT : I30_USB_VERSION_FAILED;
            }
        }
        if (status != wanted)
            wrong = 1;
        return;
    }
    if (statuses >= COUNT(expected) || expected[statuses++] != status)
        wrong = 1;
}

static int normal_sequence(void)
{
    cancel_point = NO_CANCEL;
    consumed = resets = statuses = wrong = 0;
    wait_result = WIN_WAIT_TIMEOUT;
    wait_for_projection(handles, report, 0);
    return !wrong && consumed == COUNT(signals) && resets + 1U == consumed &&
           statuses == COUNT(expected);
}

static int stop_sequence(enum CancelPoint point, unsigned signal, uint32_t stop_result)
{
    cancel_point = point;
    late_signal = signal;
    injected_result = stop_result;
    consumed = resets = statuses = wrong = 0;
    wait_result = WIN_WAIT_TIMEOUT;
    wait_for_projection(handles, report, 0);
    if (point == AFTER_LAST_CHECK)
        return !wrong && wait_result == 0 && consumed == 2 && resets == 1 && statuses == 2;
    return !wrong && wait_result == stop_result && consumed == 1 &&
           resets == (point == DURING_RESET) && statuses == (stop_result ? 2 : 1);
}

int exercise(void)
{
    for (unsigned i = 0; i < COUNT(handles); ++i)
        handles[i] = (CE_HANDLE)(i + 1U);
    if (!normal_sequence())
        return 1;
    for (unsigned signal = PROJECTION_FAILURE; signal <= PROJECTION_READY; ++signal) {
        if (!stop_sequence(AFTER_WAIT, signal, 0) || !stop_sequence(DURING_RESET, signal, 0) ||
            !stop_sequence(AFTER_WAIT, signal, UINT32_MAX) || !stop_sequence(DURING_RESET, signal, UINT32_MAX) ||
            !stop_sequence(AFTER_LAST_CHECK, signal, 0))
            return signal;
    }
    return !normal_sequence();
}
