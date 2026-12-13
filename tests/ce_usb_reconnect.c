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

uint32_t WaitForMultipleObjects(uint32_t n, const CE_HANDLE *events, int all, uint32_t timeout)
{
    if (n != COUNT(handles) || events != handles || all || timeout != 0xffffffffU ||
        consumed >= COUNT(signals) || consumed != resets) {
        wrong = 1;
        return PROJECTION_CANCEL;
    }
    return signals[consumed++];
}

int EventModify(CE_HANDLE event, uint32_t action)
{
    if (resets >= consumed || event != handles[signals[resets]] || action != 2U)
        return 0;
    ++resets;
    return 1;
}

static void report(void *context, enum I30UsbProjectionStatus status)
{
    (void)context;
    if (statuses >= COUNT(expected) || expected[statuses++] != status)
        wrong = 1;
}

int exercise(void)
{
    for (unsigned i = 0; i < COUNT(handles); ++i)
        handles[i] = (CE_HANDLE)(i + 1U);
    wait_for_projection(handles, report, 0);
    return wrong || consumed != COUNT(signals) || resets + 1U != consumed ||
           statuses != COUNT(expected);
}
