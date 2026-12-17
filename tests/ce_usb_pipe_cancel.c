/* Exercise production pipe ownership against a stop event signaled by a driver call. */
#include "../src/ce/ce_aa_usb_client.c"

enum Scenario { CANCEL_BEFORE, CANCEL_IN_OPEN, CANCEL_OUT_OPEN, OUT_OPEN_FAIL, OUT_CLOSE_FAIL, LIVE };
static enum Scenario scenario;
static unsigned cancelled, opened, exchanged, closed;

void OutputDebugStringW(const CE_WCHAR *text) { (void)text; }
uint32_t GetTickCount(void) { return 0; }
void Sleep(uint32_t ms) { (void)ms; }
uint32_t WaitForSingleObject(CE_HANDLE gate, uint32_t ms)
{
    (void)gate; (void)ms;
    return cancelled ? 0 : WAIT_TIMEOUT;
}

static CE_HANDLE open_pipe(CE_HANDLE device, const uint8_t *descriptor)
{
    (void)device;
    unsigned endpoint = descriptor[2];
    ++opened;
    if ((scenario == CANCEL_IN_OPEN && endpoint == 0x81) ||
        (scenario == CANCEL_OUT_OPEN && endpoint == 0x01))
        cancelled = 1;
    if (scenario == OUT_OPEN_FAIL && endpoint == 0x01)
        return 0;
    return (CE_HANDLE)(uintptr_t)endpoint;
}

static int close_pipe(CE_HANDLE pipe)
{
    closed = (closed << 8) | (unsigned)(uintptr_t)pipe;
    return scenario != OUT_CLOSE_FAIL || (uintptr_t)pipe != 0x01;
}

enum I30WireResult i30_aa_negotiate_version(const I30Link *wire, uint16_t *minor)
{
    (void)wire;
    *minor = 6;
    ++exchanged;
    return I30_WIRE_OK;
}

static int verify(enum Scenario step, unsigned expected_opens, unsigned expected_closes)
{
    static const UsbEndpoint endpoints[] = {
        { .size = sizeof(UsbEndpoint), .descriptor = {7, 5, 0x81, USB_BULK, 0, 2} },
        { .size = sizeof(UsbEndpoint), .descriptor = {7, 5, 0x01, USB_BULK, 0, 2} },
    };
    static const UsbInterface data = {
        .size = sizeof(UsbInterface), .descriptor = {9, 4, 0, 0, 2, USB_VENDOR_CLASS},
        .endpoints = endpoints,
    };
    static const UsbFunctions api = {.open_pipe = open_pipe, .close_pipe = close_pipe};
    UsbLink link = {.api = &api, .stop = (CE_HANDLE)2};
    int accepted = 0;
    scenario = step;
    cancelled = step == CANCEL_BEFORE;
    opened = exchanged = closed = 0;
    int success = negotiate(&link, (CE_HANDLE)1, &data, &accepted);
    int expected_success = step == LIVE;
    int expected_attachment = expected_success || step == OUT_CLOSE_FAIL;
    return success == expected_success && accepted == expected_attachment &&
           exchanged == (unsigned)expected_attachment && opened == expected_opens && closed == expected_closes;
}

int exercise(void)
{
    return !verify(CANCEL_BEFORE, 0, 0) || !verify(LIVE, 2, 0x0181) ||
           !verify(CANCEL_IN_OPEN, 1, 0x81) || !verify(LIVE, 2, 0x0181) ||
           !verify(CANCEL_OUT_OPEN, 2, 0x0181) || !verify(LIVE, 2, 0x0181) ||
           !verify(OUT_OPEN_FAIL, 2, 0x81) || !verify(LIVE, 2, 0x0181) ||
           !verify(OUT_CLOSE_FAIL, 2, 0x0181) || !verify(LIVE, 2, 0x0181);
}
