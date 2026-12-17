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
enum CancelPoint { NO_CANCEL, AFTER_WAIT, DURING_RESET };
static enum CancelPoint cancel_point;
static unsigned late_signal, cancelled;

uint32_t WaitForSingleObject(CE_HANDLE handle, uint32_t timeout)
{
    if (handle != handles[PROJECTION_CANCEL] || timeout)
        wrong = 1;
    return cancelled ? 0 : WIN_WAIT_TIMEOUT;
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
            cancelled = 1;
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
        cancelled = 1;
    return 1;
}

static void report(void *context, enum I30UsbProjectionStatus status)
{
    (void)context;
    if (cancel_point) {
        if (statuses++ || status != I30_USB_WAITING)
            wrong = 1;
        return;
    }
    if (statuses >= COUNT(expected) || expected[statuses++] != status)
        wrong = 1;
}

static int normal_sequence(void)
{
    cancel_point = NO_CANCEL;
    consumed = resets = statuses = wrong = cancelled = 0;
    wait_for_projection(handles, report, 0);
    return !wrong && consumed == COUNT(signals) && resets + 1U == consumed &&
           statuses == COUNT(expected);
}

static int cancel_sequence(enum CancelPoint point, unsigned signal)
{
    cancel_point = point;
    late_signal = signal;
    consumed = resets = statuses = wrong = cancelled = 0;
    wait_for_projection(handles, report, 0);
    return !wrong && cancelled && consumed == 1 && resets == (point == DURING_RESET) && statuses == 1;
}

int exercise(void)
{
    for (unsigned i = 0; i < COUNT(handles); ++i)
        handles[i] = (CE_HANDLE)(i + 1U);
    return !normal_sequence() ||
           !cancel_sequence(AFTER_WAIT, PROJECTION_READY) ||
           !cancel_sequence(AFTER_WAIT, PROJECTION_FAILURE) ||
           !cancel_sequence(DURING_RESET, PROJECTION_READY) ||
           !cancel_sequence(DURING_RESET, PROJECTION_FAILURE) ||
           !normal_sequence();
}
