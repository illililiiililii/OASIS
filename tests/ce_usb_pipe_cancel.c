/* Exercise production pipe ownership against a stop event signaled by a driver call. */
#include "../src/ce/ce_aa_usb_client.c"

enum Scenario { CANCEL_BEFORE, CANCEL_IN_OPEN, CANCEL_OUT_OPEN, OUT_OPEN_FAIL, OUT_CLOSE_FAIL,
                IN_CLOSE_FAIL, BOTH_CLOSE_FAIL, CANCEL_OUT_CLOSE, CANCEL_IN_CLOSE, CANCEL_READY_OPEN,
                READY_OPEN_FAIL, READY_SET_FAIL, READY_GATE_WAIT_FAIL, LIVE };
static enum Scenario scenario;
static unsigned cancelled, opened, exchanged, closed;
enum Event { GATE = 1, SWITCH, READY, FAILURE, EVENTS };
static unsigned references[EVENTS], signals[EVENTS], invalid;

static const UsbEndpoint endpoints[] = {
    { .size = sizeof(UsbEndpoint), .descriptor = {7, 5, 0x81, USB_BULK, 0, 2} },
    { .size = sizeof(UsbEndpoint), .descriptor = {7, 5, 0x01, USB_BULK, 0, 2} },
};
static const UsbInterface data = {
    .size = sizeof(UsbInterface), .descriptor = {9, 4, 0, 0, 2, USB_VENDOR_CLASS},
    .endpoints = endpoints,
};
static const UsbConfig config = {
    .size = sizeof(UsbConfig), .interface_count = 1, .interfaces = &data,
};
static const UsbDevice accessory = {
    .size = sizeof(UsbDevice), .descriptor = {18, 1, 0, 0, 0, 0, 0, 0, 0xd1, 0x18, 0x00, 0x2d},
    .active = &config,
};

static int same_name(const CE_WCHAR *a, const CE_WCHAR *b)
{
    while (*a && *a == *b) {
        ++a;
        ++b;
    }
    return *a == *b;
}

CE_HANDLE CreateEventW(void *security, int manual, int initial, const CE_WCHAR *name)
{
    static const CE_WCHAR *const names[EVENTS] = {0, I30_AA_GATE, I30_AA_SWITCH, I30_AA_READY, I30_AA_FAILURE};
    (void)security; (void)manual; (void)initial;
    for (unsigned event = GATE; event < EVENTS; ++event) {
        if (same_name(name, names[event])) {
            if (event == READY && scenario == READY_OPEN_FAIL)
                return 0;
            if (event == READY && scenario == CANCEL_READY_OPEN)
                cancelled = 1;
            ++references[event];
            return (CE_HANDLE)(uintptr_t)event;
        }
    }
    return 0;
}

uint32_t GetLastError(void) { return EVENT_ALREADY_EXISTS; }
int CloseHandle(CE_HANDLE handle)
{
    unsigned event = (unsigned)(uintptr_t)handle;
    if (event < GATE || event >= EVENTS || !references[event]) {
        ++invalid;
        return 0;
    }
    --references[event];
    return 1;
}

int EventModify(CE_HANDLE handle, uint32_t action)
{
    unsigned event = (unsigned)(uintptr_t)handle;
    if (event < GATE || event >= EVENTS || !references[event] || action != 3U) {
        ++invalid;
        return 0;
    }
    if (event == READY && scenario == READY_SET_FAIL)
        return 0;
    ++signals[event];
    return 1;
}

void OutputDebugStringW(const CE_WCHAR *text) { (void)text; }
uint32_t GetTickCount(void) { return 0; }
void Sleep(uint32_t ms) { (void)ms; }
uint32_t WaitForSingleObject(CE_HANDLE gate, uint32_t ms)
{
    (void)gate; (void)ms;
    if (scenario == READY_GATE_WAIT_FAIL && references[READY])
        return UINT32_MAX;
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
    unsigned endpoint = (unsigned)(uintptr_t)pipe;
    closed = (closed << 8) | endpoint;
    if ((scenario == CANCEL_OUT_CLOSE && endpoint == 0x01) ||
        (scenario == CANCEL_IN_CLOSE && endpoint == 0x81))
        cancelled = 1;
    return scenario != BOTH_CLOSE_FAIL &&
           !(scenario == OUT_CLOSE_FAIL && endpoint == 0x01) &&
           !(scenario == IN_CLOSE_FAIL && endpoint == 0x81);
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

static const UsbDevice *device_info(CE_HANDLE device) { (void)device; return &accessory; }
static int unexpected_transfer(CE_HANDLE transfer) { (void)transfer; ++invalid; return 0; }
static int unexpected_status(CE_HANDLE transfer, uint32_t *length, uint32_t *error)
{
    (void)length; (void)error;
    return unexpected_transfer(transfer);
}
static CE_HANDLE unexpected_bulk(CE_HANDLE pipe, UsbNotify callback, void *context, uint32_t flags,
                                 uint32_t size, void *buffer, uint32_t physical)
{
    (void)callback; (void)context; (void)flags; (void)size; (void)buffer; (void)physical;
    unexpected_transfer(pipe);
    return 0;
}
static CE_HANDLE unexpected_vendor(CE_HANDLE device, UsbNotify callback, void *context, uint32_t flags,
                                   const UsbRequest *request, void *buffer, uint32_t physical)
{
    (void)request;
    return unexpected_bulk(device, callback, context, flags, 0, buffer, physical);
}

static int verify_attach(enum Scenario step)
{
    static const UsbFunctions api = {
        .size = 0xacU, .device_info = device_info, .vendor_transfer = unexpected_vendor,
        .open_pipe = open_pipe, .close_pipe = close_pipe, .bulk_transfer = unexpected_bulk,
        .complete = unexpected_transfer, .status = unexpected_status, .close_transfer = unexpected_transfer,
    };
    int accepted = 0;
    scenario = step;
    cancelled = invalid = opened = exchanged = closed = 0;
    for (unsigned event = GATE; event < EVENTS; ++event)
        references[event] = signals[event] = 0;
    int result = USBDeviceAttach((CE_HANDLE)1, &api, &data, 0, &accepted, 0, 0);
    for (unsigned event = GATE; event < EVENTS; ++event)
        if (references[event])
            return 0;
    return !invalid && result == 1 && accepted == 1 && opened == 2 && exchanged == 1 &&
           closed == 0x0181 && signals[SWITCH] == 1 && signals[READY] == (step == LIVE) &&
           signals[FAILURE] == (step != LIVE);
}

int exercise(void)
{
    return !verify(CANCEL_BEFORE, 0, 0) || !verify(LIVE, 2, 0x0181) ||
           !verify(CANCEL_IN_OPEN, 1, 0x81) || !verify(LIVE, 2, 0x0181) ||
           !verify(CANCEL_OUT_OPEN, 2, 0x0181) || !verify(LIVE, 2, 0x0181) ||
           !verify(OUT_OPEN_FAIL, 2, 0x81) || !verify(LIVE, 2, 0x0181) ||
           !verify(OUT_CLOSE_FAIL, 2, 0x0181) || !verify(LIVE, 2, 0x0181) ||
           !verify_attach(CANCEL_OUT_CLOSE) || !verify_attach(LIVE) ||
           !verify_attach(CANCEL_IN_CLOSE) || !verify_attach(LIVE) ||
           !verify_attach(CANCEL_READY_OPEN) || !verify_attach(LIVE) ||
           !verify_attach(OUT_CLOSE_FAIL) || !verify_attach(LIVE) ||
           !verify_attach(IN_CLOSE_FAIL) || !verify_attach(LIVE) ||
           !verify_attach(BOTH_CLOSE_FAIL) || !verify_attach(LIVE) ||
           !verify_attach(READY_OPEN_FAIL) || !verify_attach(LIVE) ||
           !verify_attach(READY_SET_FAIL) || !verify_attach(LIVE) ||
           !verify_attach(READY_GATE_WAIT_FAIL) || !verify_attach(LIVE);
}
