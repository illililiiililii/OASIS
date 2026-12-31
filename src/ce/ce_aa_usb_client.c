#include "aa_wire.h"
#ifdef OASIS_STAGE64
#if !defined(OASIS_FUSION58) || defined(I30_DEVICE_BUILD)
#error Stage timestamps are confined to the PC USB bridge.
#endif
extern void o50(unsigned, unsigned, unsigned, unsigned);
#endif
#include "ce_aa_usb.h"
#ifdef I30_NATIVE_TLS
#include "ce_aa_tls.h"
#endif
#ifdef I30_FIELD_DIAGNOSTICS
#include "ce_aa_field_diag.h"
#define USB_FIELD(link, event, a, b) i30_field_event(&(link)->diag, event, a, b)
#else
#define USB_FIELD(link, event, a, b) ((void)0)
#endif
#include <stddef.h>
#include <string.h>

/* Layout checked against GD13MY .061 usbd.dll and the stock usbmsc client. */
typedef struct UsbEndpoint {
    uint32_t size;
    uint8_t descriptor[7];
    const void *extension;
    uint32_t extension_size;
} UsbEndpoint;

typedef struct UsbInterface {
    uint32_t size;
    uint8_t descriptor[9];
    uint32_t extension_size;
    const UsbEndpoint *endpoints;
    const void *extension;
} UsbInterface;

typedef struct UsbConfig {
    uint32_t size;
    uint8_t descriptor[9];
    const void *extension;
    uint32_t interface_count;
    const UsbInterface *interfaces;
    uint32_t extension_size;
} UsbConfig;

typedef struct UsbDevice {
    uint32_t size;
    uint8_t descriptor[18];
    const UsbConfig *configurations;
    const UsbConfig *active;
} UsbDevice;

typedef struct UsbRequest {
    uint8_t request_type, request;
    uint16_t value, index, length;
} UsbRequest;

typedef uint32_t (*UsbNotify)(void *);

typedef struct UsbFunctions {
    uint32_t size;
    void (*unused1[12])(void);
    const UsbDevice *(*device_info)(CE_HANDLE);
    CE_HANDLE (*vendor_transfer)(CE_HANDLE, UsbNotify, void *, uint32_t, const UsbRequest *, void *, uint32_t);
    void (*unused2[8])(void);
    CE_HANDLE (*open_pipe)(CE_HANDLE, const uint8_t *);
    void (*unused3[2])(void);
    int (*close_pipe)(CE_HANDLE);
    void (*unused4[2])(void);
    CE_HANDLE (*bulk_transfer)(CE_HANDLE, UsbNotify, void *, uint32_t, uint32_t, void *, uint32_t);
    void (*unused5[2])(void);
    int (*complete)(CE_HANDLE);
    int (*status)(CE_HANDLE, uint32_t *, uint32_t *);
    void (*unused6[2])(void);
    int (*close_transfer)(CE_HANDLE);
} UsbFunctions;

#if defined(__arm__)
_Static_assert(offsetof(UsbDevice, active) == 0x1c, "CE USB device layout");
_Static_assert(offsetof(UsbConfig, interfaces) == 0x18, "CE USB configuration layout");
_Static_assert(sizeof(UsbInterface) == 0x1c && offsetof(UsbInterface, endpoints) == 0x14, "CE USB interface layout");
_Static_assert(sizeof(UsbEndpoint) == 0x14, "CE USB endpoint stride");
_Static_assert(offsetof(UsbFunctions, vendor_transfer) == 0x38, "CE USB vendor function offset");
_Static_assert(offsetof(UsbFunctions, open_pipe) == 0x5c, "CE USB pipe function offset");
_Static_assert(offsetof(UsbFunctions, bulk_transfer) == 0x74, "CE USB bulk function offset");
_Static_assert(offsetof(UsbFunctions, close_transfer) == 0x90, "CE USB transfer cleanup offset");
_Static_assert(sizeof(UsbRequest) == 8, "USB setup packet size");
#if defined(OASIS_FENCE87) && (!defined(OASIS_SETUP86) || !defined(OASIS_PEER70) || defined(I30_DEVICE_BUILD))
#error fence87 requires the PC setup86 and notified USB ownership checks
#endif
#ifdef OASIS_SETUP86
#if !defined(OASIS_POLL86) || defined(I30_DEVICE_BUILD)
#error setup86 requires the isolated PC poll86 candidate
#endif
typedef struct {
    UsbRequest setup;
    uint8_t payload[36];
} Setup86;
#endif
#endif

enum { USB_IN = 0x80, USB_NO_WAIT = 0x100, USB_SHORT_TRANSFER_OK = 0x200, USB_BULK = 2,
       USB_MASS_STORAGE = 8, USB_VENDOR_CLASS = 0xff, USB_ADB_SUBCLASS = 0x42 };
enum { USB_INTERFACE_COUNT_MAX = 32, USB_ENDPOINT_COUNT_MAX = 16 };
enum { EVENT_ALREADY_EXISTS = 183, WAIT_TIMEOUT = 258 };
#ifndef I30_AA_DIAGNOSTICS
#define I30_AA_DIAGNOSTICS 0
#endif
enum { USB_TRANSFER_CONTROL, USB_TRANSFER_BULK_IN, USB_TRANSFER_BULK_OUT };
/* The local diagnostic profile runs the guest clock about 30x faster than wall
 * time. Keep its resident video idle deadline long enough for a real phone to
 * open the channel and produce a frame; the production deadline is unchanged. */
#ifdef I30_LOCAL_MTLS_TEST
enum { USB_VERSION_MS = 3000, USB_TLS_MS = 8000, USB_VIDEO_MS = 9000000U };
#else
enum { USB_VERSION_MS = 3000, USB_TLS_MS = 8000, USB_VIDEO_MS = 20000 };
#endif

enum UsbDeadlineStage { USB_STAGE_VERSION, USB_STAGE_TLS, USB_STAGE_VIDEO };

#if defined(I30_VIDEO_BATCH_READ) || defined(OASIS_PCM_WINDOW)
#ifdef OASIS_PCM_SPAN_TRIAL
/* PC A/B only. After the first 512-byte packet, the encrypted 8 KiB
 * message has 15 full packets before its final partial transfer. */
enum { USB_BATCH_BYTES = 15 * 512 };
#else
enum { USB_BATCH_BYTES = 4096 };
#endif
CE_HANDLE LocalAlloc(uint32_t, uint32_t);
CE_HANDLE LocalFree(CE_HANDLE);
#endif

#ifdef OASIS_NOTIFY65
#if !defined(OASIS_OVERLAP64) || defined(I30_DEVICE_BUILD)
#error PC .061 only
#endif
/* The pinned .061 USBD event thunk dereferences a pointer to a handle.
 * It resides in the OS, never in the client DLL. Keep both the argument
 * and the transfer buffer off the stack through cancellation. */
typedef struct {
    CE_HANDLE event;
    uint8_t packet[512];
} Out65;
#endif

typedef struct UsbLink {
#ifdef OASIS_NOTIFY65
    Out65 *out65;
#ifdef OASIS_DUPLEX65
    Out65 *in65;
#endif
#endif
    const UsbFunctions *api;
#ifdef I30_FIELD_DIAGNOSTICS
    I30FieldDiag diag;
#endif
    CE_HANDLE stop, input, output, video, out_pending, out_progress;
    uint32_t start;
    unsigned offset, used, read_size, timeout, stage;
#if I30_AA_DIAGNOSTICS
    unsigned diag_transfer_count[3];
#endif
    void (*set_read_size)(void *, unsigned);
#ifdef I30_NATIVE_TLS
    I30ReadPoll poll;
    void *poll_context;
    int resident;
#endif
#if defined(I30_VIDEO_BATCH_READ) || defined(OASIS_PCM_WINDOW)
    uint8_t *batch;
#ifdef OASIS_BORROW83
#if !defined(OASIS_PREFIX81) || defined(I30_DEVICE_BUILD)
#error Only the isolated PC prefix candidate may retain a completed batch.
#endif
    unsigned borrowed83;
#endif
#endif
#ifdef OASIS_TAIL59
    unsigned packet59;
#endif
#ifdef OASIS_OVERLAP64
#if !defined(OASIS_STAGE64) || !defined(OASIS_PCM_WINDOW) || defined(OASIS_TAIL59)
#error Only the pinned PC audio trial owns one future IN in batch.
#endif
    CE_HANDLE next_in;
#ifdef OASIS_PEER70
#if defined(I30_DEVICE_BUILD) || !defined(OASIS_DUPLEX65)
#error PC duplex callback trial only
#endif
    unsigned out_retired70;
#endif
#endif
#ifdef OASIS_POLL86
#if defined(I30_DEVICE_BUILD) || !defined(OASIS_BORROW85) || !defined(OASIS_PREFIX81)
#error poll86 is for the PC borrow85 candidate only
#endif
    uint8_t *rx86;
    unsigned retained86;
#endif
    uint8_t staged[512];
} UsbLink;

#ifdef OASIS_POLL86
static void release86(UsbLink *link)
{
    if (link->rx86) {
        if (LocalFree(link->rx86)) o50(81,1,0,1);
        link->rx86 = 0;
    }
}
#endif

int i30_ce_entry(CE_HANDLE module, uint32_t reason, void *reserved)
{
    (void)module;
    (void)reason;
    (void)reserved;
    return 1;
}

static unsigned le16(const uint8_t *p)
{
    return p[0] | (unsigned)p[1] << 8;
}

static int running(CE_HANDLE stop)
{
    return WaitForSingleObject(stop, 0) == WAIT_TIMEOUT;
}

static int transfer_allowed(const UsbLink *link)
{
#ifdef OASIS_FENCE87
    if (link->retained86) return 0;
#endif
    return running(link->stop) && GetTickCount() - link->start < link->timeout;
}

#if I30_AA_DIAGNOSTICS
static void aa_diag_number(const CE_WCHAR *label, uint32_t value);
#endif

static void report_deadline(UsbLink *link, unsigned kind)
{
    const CE_WCHAR *message;
    if (!running(link->stop)) {
        USB_FIELD(link, "usb_gate_cancelled", kind, link->stage);
        message = kind == 1U ? L"i30 CE USB read cancelled.\r\n" :
                  kind == 2U ? L"i30 CE USB write cancelled.\r\n" :
                               L"i30 CE USB transfer cancelled.\r\n";
    } else {
        USB_FIELD(link, "usb_deadline", kind, link->stage);
        message = kind == 1U ? L"i30 CE USB read deadline reached.\r\n" :
                  kind == 2U ? L"i30 CE USB write deadline reached.\r\n" :
                               L"i30 CE USB transfer timed out.\r\n";
    }
    OutputDebugStringW(message);
#if I30_AA_DIAGNOSTICS
    OutputDebugStringW(L"I30_AA_DIAG event=usb_deadline_or_cancel\r\n");
    aa_diag_number(L"I30_AA_DIAG guest_tick=", GetTickCount());
    aa_diag_number(L"I30_AA_DIAG transfer_kind=", kind);
    aa_diag_number(L"I30_AA_DIAG stage=", link->stage);
#endif
#ifdef I30_LOCAL_MTLS_TEST
    if (running(link->stop)) {
        if (link->stage == USB_STAGE_VIDEO)
            OutputDebugStringW(L"i30 CE USB deadline stage=video.\r\n");
        else if (link->stage == USB_STAGE_TLS)
            OutputDebugStringW(L"i30 CE USB deadline stage=tls.\r\n");
        else
            OutputDebugStringW(L"i30 CE USB deadline stage=version.\r\n");
    }
#endif
}

static CE_HANDLE open_session_event(const CE_WCHAR *name, int manual_reset)
{
    /* Match the menu's named manual-reset events using the CE object API. */
    CE_HANDLE event = CreateEventW(0, manual_reset, 0, name);
    if (event && GetLastError() != EVENT_ALREADY_EXISTS) {
        CloseHandle(event);
        return 0;
    }
    return event;
}

static CE_HANDLE session_event(const CE_WCHAR *name)
{
    return open_session_event(name, 1);
}

enum StatusPublication { STATUS_FAILED, STATUS_PUBLISHED, STATUS_CANCELLED };

static enum StatusPublication signal_status_while_running(const CE_WCHAR *name, CE_HANDLE stop)
{
    CE_HANDLE event = session_event(name);
    const uint32_t gate_wait = stop ? WaitForSingleObject(stop, 0) : WAIT_TIMEOUT;
    enum StatusPublication result = gate_wait == 0 ? STATUS_CANCELLED : STATUS_FAILED;
    if (event) {
        if (gate_wait == WAIT_TIMEOUT && SetEvent(event))
            result = STATUS_PUBLISHED;
        CloseHandle(event);
    }
    return result;
}

static void signal_status(const CE_WCHAR *name)
{
    (void)signal_status_while_running(name, 0);
}

static void transfer_error(uint32_t code)
{
    static const char hex[] = "0123456789abcdef";
    static const CE_WCHAR message[] = L"i30 CE USB transfer error: 0x00000000\r\n";
    CE_WCHAR line[sizeof(message) / sizeof(message[0])];
    for (unsigned i = 0; i < sizeof(line) / sizeof(line[0]); ++i)
        line[i] = message[i];
    for (unsigned i = 0; i < 8; ++i)
        line[sizeof(line) / sizeof(line[0]) - 4U - i] = hex[(code >> (4U * i)) & 15U];
    OutputDebugStringW(line);
}

#if I30_AA_DIAGNOSTICS
static void aa_diag_number(const CE_WCHAR *label, uint32_t value)
{
    CE_WCHAR line[96];
    unsigned length = 0, digits = 0;
    char reverse[10];
    while (*label && length < 82U)
        line[length++] = *label++;
    do {
        reverse[digits++] = (char)('0' + value % 10U);
        value /= 10U;
    } while (value);
    while (digits)
        line[length++] = (CE_WCHAR)reverse[--digits];
    line[length++] = '\r';
    line[length++] = '\n';
    line[length] = 0;
    OutputDebugStringW(line);
}
#endif

static int finish(UsbLink *link, CE_HANDLE transfer, unsigned capacity, int reading, unsigned kind)
{
#ifdef OASIS_PACE51
    unsigned fast = link->stage == USB_STAGE_VIDEO ? 3 : 0;
#elif defined(I30_VIDEO_FAST_POLL)
    unsigned pause_ms = reading && link->stage == USB_STAGE_VIDEO ? 1U : 10U;
#endif
    uint32_t length = 0, error = 1;
    int result = -1, completed = 0, interrupted = 0;
#if I30_AA_DIAGNOSTICS
    uint32_t started = GetTickCount();
    int reported_wait = 0;
#else
    (void)kind;
#endif
#ifdef OASIS_NOTIFY65
    Out65 *job = kind == USB_TRANSFER_BULK_OUT ? link->out65 : 0;
#ifdef OASIS_DUPLEX65
    if (kind == USB_TRANSFER_BULK_IN) job = link->in65;
#endif
    int observed = !job;
#ifdef OASIS_DUPLEX65
    if (transfer && job && WaitForSingleObject(job->event, 0) == 0) observed = 1;
#endif
#endif
    if (!transfer) {
        USB_FIELD(link, "usb_submit_failed", kind, link->stage);
        OutputDebugStringW(L"i30 CE USB transfer submission failed.\r\n");
#if I30_AA_DIAGNOSTICS
        OutputDebugStringW(L"I30_AA_DIAG event=usb_transfer_submission_failed\r\n");
        aa_diag_number(L"I30_AA_DIAG guest_tick=", GetTickCount());
        aa_diag_number(L"I30_AA_DIAG requested_bytes=", capacity);
        aa_diag_number(L"I30_AA_DIAG transfer_kind=", kind);
#endif
        return -1;
    }
    while (transfer_allowed(link)) {
#ifdef OASIS_NOTIFY65
        if (observed && link->api->complete(transfer)) {
#else
        if (link->api->complete(transfer)) {
#endif
            completed = 1;
            if (!link->api->status(transfer, &length, &error)) {
                OutputDebugStringW(L"i30 CE USB transfer status unavailable.\r\n");
                USB_FIELD(link, "usb_status_unavailable", kind, link->stage);
            } else if (error) {
                transfer_error(error);
                USB_FIELD(link, "usb_transfer_status", kind, error);
            } else if (length > capacity) {
                OutputDebugStringW(L"i30 CE USB transfer length exceeds request.\r\n");
                USB_FIELD(link, "usb_invalid_length", length, capacity);
            } else {
                result = (int)length;
            }
            break;
        }
#if I30_AA_DIAGNOSTICS
        if (!reported_wait && kind == USB_TRANSFER_BULK_IN && link->stage == USB_STAGE_VIDEO &&
            GetTickCount() - started >= 1000U) {
            reported_wait = 1;
            OutputDebugStringW(L"I30_AA_DIAG event=usb_bulk_in_pending\r\n");
            aa_diag_number(L"I30_AA_DIAG guest_tick=", GetTickCount());
            aa_diag_number(L"I30_AA_DIAG requested_bytes=", capacity);
        }
#endif
#ifdef I30_NATIVE_TLS
        if (reading && link->poll && !link->poll(link->poll_context)) {
            OutputDebugStringW(L"i30 CE USB receive interrupted by projection output failure.\r\n");
            USB_FIELD(link, "usb_projection_interrupted", kind, link->stage);
            interrupted = 1;
            break;
        }
#else
        (void)reading;
#endif
#ifdef I30_FIELD_ACCEL_DETAIL
        if (reading && link->stage == USB_STAGE_VIDEO && link->diag.file)
            ++link->diag.stages.rx_waits;
#endif
#ifdef OASIS_PACE51
        /* Short IN and ACK transfers share the same sequential session thread.
         * Bound extra polls even if no data arrives. Keep the stop check. */
#ifdef OASIS_STAGE64
        o50(66,kind,fast,0);
#endif
#ifdef OASIS_NOTIFY65
        if (!observed) {
            unsigned status = WaitForSingleObject(job->event, fast > 1 ? 1 : fast ? 3 : 10);
            if (!status) observed = 1;
            else if (status != WAIT_TIMEOUT) break;
        } else
#endif
        Sleep(fast > 1 ? 1 : fast ? 3 : 10);
#ifdef OASIS_STAGE64
        o50(67,kind,fast,0);
#endif
        if (fast) --fast;
#elif defined(I30_VIDEO_FAST_POLL)
        Sleep(pause_ms);
        pause_ms = 10U;
#else
        Sleep(10);
#endif
    }
#ifdef OASIS_PEER70
    /* A nested OUT can fail while the outstanding IN completes. Recheck
     * before CloseTransfer. This proves ownership only, never IO success. */
    unsigned retired70 = completed;
    if (!completed && job) {
        if (!observed) observed = WaitForSingleObject(job->event,0)==0;
        retired70 = observed && link->api->complete(transfer);
        o50(100,kind,observed,retired70);
    }
    if (retired70 && !completed) completed=1; /* result remains -1 */
#endif
    /* Stock CloseTransfer aborts unfinished transfers before releasing the handle. */
#if I30_AA_DIAGNOSTICS
    if (kind == USB_TRANSFER_BULK_OUT && link->stage != USB_STAGE_VERSION)
        aa_diag_number(L"I30_AA_DIAG usb_tls_out_close_tick=", GetTickCount());
#endif
#ifdef OASIS_NOTIFY65
#ifdef OASIS_DUPLEX65
    if (!completed && reading && job) {
        link->in65 = 0;
        link->batch = 0;
        o50(81,1,1,0);
    }
#endif
    if (!completed && transfer == link->next_in) {
        link->batch = 0;
        OutputDebugStringW(L"O64 IN cancellation failed.\r\n");
    }
#endif
#ifdef OASIS_POLL86
    int closed = link->api->close_transfer(transfer);
#ifdef OASIS_FENCE87
    /* A failed notified read can clear in65. A retry must not switch to
     * polling on a pipe that still owns a buffer. Likewise a failed nested
     * write must stop new requests. The outstanding peer is still drained
     * by finish or by the session teardown. Never reclaim on close alone. */
    if (job && (!completed || !closed)) {
        link->retained86 = 1;
        if (reading && completed) {
            link->in65 = 0;
            link->batch = 0;
            o50(81,1,1,0);
        }
    }
#endif
#ifdef OASIS_SETUP86
    /* During enumeration and version exchange the polled setup, payload
     * and version OUT may still belong to the driver, even after close. */
    if (!job && (kind == USB_TRANSFER_CONTROL || kind == USB_TRANSFER_BULK_OUT) &&
        (!completed || !closed)) {
        link->retained86 = 1;
        o50(81,kind,1,0);
    }
#endif
    /* No IN event before video, or after CreateEvent failed. Do not
     * release a polled destination across an unconfirmed cancellation. */
    if (kind == USB_TRANSFER_BULK_IN && !job && (!completed || !closed)) {
        link->retained86 = 1;
        if (capacity <= sizeof(link->staged)) link->rx86 = 0;
        else link->batch = 0;
        o50(81,1,1,0);
    }
    if (!closed) {
#else
    if (!link->api->close_transfer(transfer)) {
#endif
        OutputDebugStringW(L"i30 CE USB transfer cleanup failed.\r\n");
        USB_FIELD(link, "usb_transfer_close_failed", kind, link->stage);
#ifdef OASIS_PCM_WINDOW
        if (!completed && kind == USB_TRANSFER_BULK_IN &&
            (capacity > sizeof(link->staged)
#ifdef OASIS_OVERLAP64
             || transfer == link->next_in
#endif
            ) && link->batch) {
            link->batch = 0; /* Intentionally retain this one uncertain allocation. */
        }
#endif
        result = -1;
    }
#ifdef OASIS_PEER70
    else if (kind==USB_TRANSFER_BULK_OUT && retired70)
        link->out_retired70=1;
#endif
    /* Startup must not proceed after a stop signaled inside a driver call.
     * Do not add another event lookup to the resident video transfer path. */
#ifdef OASIS_VERSION_RETURN
    /* A completed version transfer can still block in status or close.
     * Check its original budget before handing bytes to the next phase.
     * Keep the AOA switch separate: its command may already have taken effect. */
    if (result >= 0 && link->stage == USB_STAGE_VERSION &&
        !(kind == USB_TRANSFER_CONTROL ? running(link->stop) : transfer_allowed(link))) {
#else
    if (result >= 0 && link->stage == USB_STAGE_VERSION && !running(link->stop)) {
#endif
        result = -1;
        report_deadline(link, kind);
    } else if (!completed && !interrupted) {
        report_deadline(link, kind);
    }
#if I30_AA_DIAGNOSTICS
    {
        unsigned sequence = ++link->diag_transfer_count[kind < 3U ? kind : 0U];
        if (sequence <= 8U || result <= 0 || error || (unsigned)(result < 0 ? 0 : result) != capacity ||
            sequence % 64U == 0U) {
            OutputDebugStringW(kind == USB_TRANSFER_BULK_IN ? L"I30_AA_DIAG event=usb_bulk_in\r\n" :
                               kind == USB_TRANSFER_BULK_OUT ? L"I30_AA_DIAG event=usb_bulk_out\r\n" :
                                                              L"I30_AA_DIAG event=usb_control_transfer\r\n");
            aa_diag_number(L"I30_AA_DIAG guest_tick=", GetTickCount());
            aa_diag_number(L"I30_AA_DIAG transfer_seq=", sequence);
            aa_diag_number(L"I30_AA_DIAG stage=", link->stage);
            aa_diag_number(L"I30_AA_DIAG requested_bytes=", capacity);
            aa_diag_number(L"I30_AA_DIAG actual_bytes=", length);
            aa_diag_number(L"I30_AA_DIAG usb_status=", error);
            aa_diag_number(L"I30_AA_DIAG transfer_complete=", completed);
            aa_diag_number(L"I30_AA_DIAG result=", result < 0 ? 0U : (unsigned)result);
            aa_diag_number(L"I30_AA_DIAG elapsed_guest_ms=", GetTickCount() - started);
        }
    }
#endif
    return result;
}

static int control(UsbLink *link, CE_HANDLE device, uint8_t code, uint16_t index, void *data, uint16_t size)
{
    UsbRequest request = {code == 51 ? 0xc0 : 0x40, code, 0, index, size};
    CE_HANDLE transfer;
    if (!transfer_allowed(link))
        return 0;
#ifdef OASIS_SETUP86
    Setup86 *job;
    if (link->retained86 || size > sizeof(job->payload) || (size && !data))
        return 0;
    job = LocalAlloc(0, sizeof(*job));
    if (!job) return 0;
    job->setup = request;
    if (code != 51 && size) memcpy(job->payload, data, size);
    transfer = link->api->vendor_transfer(device, 0, 0,
               USB_NO_WAIT | (code == 51 ? USB_IN : 0U), &job->setup, size ? job->payload : 0, 0);
    int ok = finish(link, transfer, size, 0, USB_TRANSFER_CONTROL) == (int)size;
    if (link->retained86) return 0;
    if (ok && code == 51 && size) memcpy(data, job->payload, size);
    if (LocalFree(job)) return 0;
    return ok;
#else
    transfer = link->api->vendor_transfer(device, 0, 0,
               USB_NO_WAIT | (code == 51 ? USB_IN : 0U), &request, data, 0);
    return finish(link, transfer, size, 0, USB_TRANSFER_CONTROL) == (int)size;
#endif
}

#ifndef I30_AOA_MANUFACTURER
#define I30_AOA_MANUFACTURER "i30 Research"
#endif
#ifndef I30_AOA_MODEL
#define I30_AOA_MODEL "Android Auto"
#endif
#ifndef I30_AOA_VERSION
#define I30_AOA_VERSION "1.0"
#endif

static int start_accessory(UsbLink *link, CE_HANDLE device)
{
    /* AARE v1.6.0 filters model only; identity fields stay build-time diagnostic options. */
    static const char identity[4][36] = {I30_AOA_MANUFACTURER, I30_AOA_MODEL, "i30 GD13MY USB test",
                                         I30_AOA_VERSION};
    uint8_t protocol[2];
    unsigned index, length;
    char payload[sizeof(identity[0])];
    int issued;
    if (!control(link, device, 51, 0, protocol, sizeof(protocol)) ||
        (le16(protocol) != 1U && le16(protocol) != 2U))
        return 0;
    for (index = 0; index < 4; ++index) {
        for (length = 0; identity[index][length]; ++length)
            payload[length] = identity[index][length];
        payload[length] = 0;
        if (!control(link, device, 52, (uint16_t)index, payload, (uint16_t)(length + 1U)))
            return 0;
    }
    /* Tell the menu before issuing START: the phone can disconnect during the transfer. */
    signal_status(I30_AA_SWITCH);
    issued = control(link, device, 53, 0, 0, 0);
    return issued;
}

static int write_link(void *opaque, const uint8_t *data, unsigned size)
{
    UsbLink *link = opaque;
#ifdef OASIS_SETUP86
    uint8_t *request;
#else
    uint8_t request[16];
#endif
    unsigned i;
    if (!transfer_allowed(link)) {
        report_deadline(link, USB_TRANSFER_BULK_OUT);
        return -1;
    }
#ifdef OASIS_SETUP86
    if (link->retained86 || link->out65 || size > 16 || (size && !data))
        return -1;
    request = LocalAlloc(0,16);
    if (!request) return -1;
#else
    if (size > sizeof(request))
        return -1;
#endif
    for (i = 0; i < size; ++i)
        request[i] = data[i];
    int sent = finish(link, link->api->bulk_transfer(link->output, 0, 0, USB_NO_WAIT,
                  size, request, 0), size, 0, USB_TRANSFER_BULK_OUT);
#ifdef OASIS_SETUP86
    if (link->retained86 || LocalFree(request)) return -1;
#endif
    return sent;
}

#ifdef OASIS_DUPLEX65
/* One reader, one persistent batch. Never pass stack storage to notified IN. */
static CE_HANDLE submit65(UsbLink *link, unsigned flags, unsigned count, uint8_t *buffer)
{
#ifdef OASIS_POLL86
    if (!link->in65 && buffer == link->staged) {
        if (count > sizeof(link->staged)) return 0;
        if (!link->rx86) link->rx86 = LocalAlloc(0, sizeof(link->staged));
        if (!link->rx86) return 0;
        buffer = link->rx86;
    }
#endif
    if (!link->in65)
        return link->api->bulk_transfer(link->input, 0, 0, flags, count, buffer, 0);
    if (!link->batch || count > USB_BATCH_BYTES) return 0;
    return link->api->bulk_transfer(link->input, (UsbNotify)0xc0632070U,
            &link->in65->event, flags, count, link->batch, 0);
}
#endif

#if defined(OASIS_PREFIX81) && (!defined(OASIS_DUPLEX65) || !defined(OASIS_PCM_WINDOW) || !defined(OASIS_PEER70) || defined(OASIS_TAIL59))
#error prefix81 requires the PC duplex packet window without speculative tail reads
#endif

static int read_window(void *opaque, uint8_t *data, unsigned capacity, int aggregate)
{
    UsbLink *link = opaque;
    unsigned count;
    int length;
    (void)aggregate;
#ifdef OASIS_POLL86
    if (link->retained86) return -1;
#endif
    if (!capacity)
        return -1;
    if (!transfer_allowed(link)) {
        report_deadline(link, USB_TRANSFER_BULK_IN);
        return -1;
    }
    if (link->offset == link->used) {
        unsigned flags = USB_IN | USB_NO_WAIT;
        unsigned request = link->read_size;
        uint8_t *buffer = link->staged;
#if defined(I30_VIDEO_BATCH_READ) || defined(OASIS_PCM_WINDOW)
#ifdef OASIS_TAIL59
        /* read_exact still needs a byte of the last packet, so the request
         * cannot depend on a *subsequent* packet. Allow a short transfer.
         * A coalesced prefix of the next record stays in staged. */
        if (aggregate && link->stage == USB_STAGE_VIDEO && link->batch &&
            link->packet59 == sizeof(link->staged) && link->read_size == link->packet59 &&
            capacity > sizeof(link->staged) && capacity < USB_BATCH_BYTES) {
            request = (capacity + 511U) & ~511U;
            buffer = link->batch;
        } else
#endif
        /* Only aggregate complete packets requested by read_exact. Reading past
         * a TLS body can deadlock if the phone is waiting for our response. */
        if (aggregate && link->stage == USB_STAGE_VIDEO && link->batch && capacity >= 2U * sizeof(link->staged)) {
            request = capacity < USB_BATCH_BYTES ? capacity : USB_BATCH_BYTES;
            request -= request % sizeof(link->staged);
            buffer = link->batch;
        }
#endif
        if (link->read_size >= sizeof(link->staged))
            flags |= USB_SHORT_TRANSFER_OK;
        for (;;) {
#ifdef I30_FIELD_ACCEL_DETAIL
            I30FieldDiag *diag = link->stage == USB_STAGE_VIDEO ? &link->diag : 0;
            I30_STAGE_BEGIN(rx_tick, diag);
#endif
#ifdef OASIS_OVERLAP64
            if (link->next_in) {
                /* The old request owns batch until finish closes its handle.
                 * The staged copy also preserves a coalesced next header. */
                request = sizeof(link->staged);
                buffer = link->staged;
                length = finish(link, link->next_in, request, 1, USB_TRANSFER_BULK_IN);
                link->next_in = 0;
                if (length > 0)
#ifdef OASIS_PREFIX81
                    buffer = link->batch;
#else
                    memcpy(buffer, link->batch, (unsigned)length);
#endif
            } else
#endif
            {
#ifdef OASIS_STAGE64
            o50(64,1,request,capacity);
#endif
#ifdef OASIS_DUPLEX65
            length = finish(link, submit65(link, flags, request, buffer), request, 1, USB_TRANSFER_BULK_IN);
#ifdef OASIS_POLL86
            if (length > 0 && !link->in65 && buffer == link->staged)
                memcpy(buffer, link->rx86, (unsigned)length);
#endif
            if (length > 0 && link->in65 && buffer == link->staged)
#ifdef OASIS_PREFIX81
                buffer = link->batch;
#else
                memcpy(buffer, link->batch, (unsigned)length);
#endif
#else
            length = finish(link, link->api->bulk_transfer(link->input, 0, 0, flags, request,
                                                          buffer, 0), request, 1,
                            USB_TRANSFER_BULK_IN);
#endif
            }
#ifdef OASIS_STAGE64
            o50(65,1,length,request);
#endif
#ifdef I30_FIELD_ACCEL_DETAIL
            I30_STAGE_END(rx_tick, diag, rx_ms);
            I30_FIELD_COUNT(diag, stages.rx_calls, 1);
            I30_FIELD_COUNT(diag, stages.rx_bytes, length > 0 ? (unsigned)length : 0U);
#endif
#ifdef I30_NATIVE_TLS
            if (length == 0 && link->stage != USB_STAGE_VERSION) {
                if (link->poll && !link->poll(link->poll_context))
                    break;
                Sleep(1); /* A successful zero-length USB packet carries no stream data. */
                if (!transfer_allowed(link)) {
                    report_deadline(link, USB_TRANSFER_BULK_IN);
                    break;
                }
                continue;
            }
            if (length > 0 && link->resident)
                link->start = GetTickCount();
#endif
            break;
        }
        if (length <= 0)
            return -1;
#if defined(I30_VIDEO_BATCH_READ) || defined(OASIS_PCM_WINDOW)
        if (buffer == link->batch) {
#if defined(OASIS_TAIL59) || defined(OASIS_PREFIX81)
            /* After handle retirement, copy the requested prefix directly.
             * Only the suffix must outlive the next submission into batch. */
            if ((unsigned)length > capacity) {
                unsigned extra = (unsigned)length - capacity;
                if (extra >= sizeof(link->staged)) return -1;
#ifdef OASIS_BORROW83
                /* One IN owner. read_pcm cannot prefetch until offset == used.
                 * OUT uses its own storage, even during a nested poll. */
                if (!link->in65 || link->next_in || (unsigned)length > sizeof(link->staged))
                    return -1;
                link->borrowed83 = 1;
                link->offset = capacity;
                link->used = (unsigned)length;
#else
                memcpy(link->staged, buffer + capacity, extra);
                link->offset = 0;
                link->used = extra;
#endif
                length = (int)capacity;
            }
#endif
            memcpy(data, buffer, (unsigned)length);
            return length;
        }
#endif
        link->offset = 0;
        link->used = (unsigned)length;
    }
    count = link->used - link->offset;
    if (count > capacity)
        count = capacity;
#ifdef OASIS_BORROW83
    if (link->borrowed83) {
        if (!link->batch || !link->in65 || link->next_in || link->used > sizeof(link->staged))
            return -1;
        memcpy(data, link->batch + link->offset, count);
        if (count == link->used - link->offset) link->borrowed83 = 0;
    } else
#endif
    memcpy(data, link->staged + link->offset, count);
    link->offset += count;
    return (int)count;
}

/* The minimum version frame is one bounded bulk read. Only trailing options,
 * when present, use an exact transfer so no partial frame remains staged. */
static int read_link(void *opaque, uint8_t *data, unsigned capacity)
{
#ifdef I30_VIDEO_BATCH_READ
    return read_window(opaque, data, capacity, 1);
#else
    return read_window(opaque, data, capacity, 0);
#endif
}

#ifdef OASIS_PCM_WINDOW
static int read_pcm(void *opaque, uint8_t *data, unsigned capacity)
{
    int n = read_window(opaque, data, capacity, 1);
#ifdef OASIS_OVERLAP64
    UsbLink *link = opaque;
    /* One 512-byte asynchronous IN, no additional thread or TLS consumer.
     * Never overwrite a staged prefix or speculate on version/handshake. */
    if (n > 0 && (unsigned)n == capacity && capacity > 5 &&
        link->stage == USB_STAGE_VIDEO && link->read_size == sizeof(link->staged) &&
#ifdef OASIS_BORROW85
        /* Allocation of the IN event can fail independently of batch.
         * A polled prefetch has no borrow owner. Read on demand instead. */
        link->in65 &&
#endif
        link->offset == link->used && link->batch && !link->next_in &&
        transfer_allowed(link)) {
        o50(64,1,sizeof(link->staged),0);
#ifdef OASIS_DUPLEX65
        link->next_in = submit65(link, USB_IN | USB_NO_WAIT | USB_SHORT_TRANSFER_OK,
                                 sizeof(link->staged), link->batch);
#else
        link->next_in = link->api->bulk_transfer(link->input, 0, 0,
            USB_IN | USB_NO_WAIT | USB_SHORT_TRANSFER_OK,
            sizeof(link->staged), link->batch, 0);
#endif
        if (!link->next_in) return -1;
    }
#endif
    return n;
}
#endif

static void set_read_size(void *opaque, unsigned size)
{
    UsbLink *link = opaque;
    if (size && size <= sizeof(link->staged))
        link->read_size = size;
}

#ifdef I30_NATIVE_TLS
static void start_video(void *opaque)
{
    UsbLink *link = opaque;
    signal_status(I30_AA_MEDIA);
    link->video = session_event(I30_AA_VIDEO_ACTIVE);
    link->resident = link->video != 0;
    /* The resident projection gets an idle deadline. Manual tests remain bounded. */
    link->start = GetTickCount();
    link->timeout = USB_VIDEO_MS;
    link->stage = USB_STAGE_VIDEO;
#if defined(I30_VIDEO_BATCH_READ) || defined(OASIS_PCM_WINDOW)
    if (!link->batch)
        link->batch = LocalAlloc(0, USB_BATCH_BYTES);
#ifdef OASIS_DUPLEX65
    if (link->out65 && link->batch && !link->in65) {
        Out65 *in = LocalAlloc(0, sizeof(*in));
        if (in) {
            in->event = CreateEventW(0, 0, 0, 0);
            if (in->event) link->in65 = in;
            else LocalFree(in);
        }
    }
#endif
#endif
#ifdef I30_LOCAL_MTLS_TEST
    OutputDebugStringW(L"i30 CE USB video deadline started for the local mTLS diagnostic.\r\n");
#endif
#if I30_AA_DIAGNOSTICS
    OutputDebugStringW(L"I30_AA_DIAG event=video_wait_started\r\n");
    aa_diag_number(L"I30_AA_DIAG guest_tick=", GetTickCount());
    aa_diag_number(L"I30_AA_DIAG video_deadline_ms=", link->timeout);
#endif
}

static void video_presented(void *opaque)
{
    UsbLink *link = opaque;
    if (link->video)
        SetEvent(link->video);
#if I30_AA_DIAGNOSTICS
    OutputDebugStringW(L"I30_AA_DIAG event=video_presented_signal\r\n");
    aa_diag_number(L"I30_AA_DIAG guest_tick=", GetTickCount());
#endif
}

static void poll_read(void *opaque, I30ReadPoll poll, void *context)
{
    UsbLink *link = opaque;
    link->poll = poll;
    link->poll_context = context;
}

static int write_tls(void *opaque, const uint8_t *data, unsigned size)
{
    UsbLink *link = opaque;
#ifdef OASIS_FENCE87
    if (link->retained86) return -1;
#endif
#ifdef OASIS_NOTIFY65
    /* Same callback that USBD supplies for its own blocking transfers.
     * Verify the three stock entry points before using this ROM-only ABI. */
    if ((uintptr_t)link->api->bulk_transfer != 0xc0632848U ||
        (uintptr_t)link->api->complete != 0xc0633038U ||
        (uintptr_t)link->api->close_transfer != 0xc0633c0cU) return -1;
    if (!link->out65) {
        Out65 *job = LocalAlloc(0, sizeof(*job));
        if (!job) return -1;
        job->event = CreateEventW(0, 0, 0, 0);
        if (!job->event) { LocalFree(job); return -1; }
        link->out65 = job;
    }
    uint8_t *packet = link->out65->packet;
#else
    uint8_t packet[512];
#endif
    unsigned sent = 0;
    while (sent < size && transfer_allowed(link)) {
        unsigned count = size - sent;
        if (count > 512U)
            count = 512U;
        memcpy(packet, data + sent, count);
        if (link->out_pending)
            SetEvent(link->out_pending);
#if I30_AA_DIAGNOSTICS
        aa_diag_number(L"I30_AA_DIAG usb_tls_out_submit_tick=", GetTickCount());
#endif
#ifdef OASIS_STAGE64
        o50(64,2,count,0);
#endif
#ifdef OASIS_NOTIFY65
        CE_HANDLE transfer = link->api->bulk_transfer(link->output, (UsbNotify)0xc0632070U,
                                                     &link->out65->event, USB_NO_WAIT, count, packet, 0);
#else
        CE_HANDLE transfer = link->api->bulk_transfer(link->output, 0, 0, USB_NO_WAIT,
                                                     count, packet, 0);
#endif
#if I30_AA_DIAGNOSTICS
        aa_diag_number(L"I30_AA_DIAG usb_tls_out_submitted_tick=", GetTickCount());
#endif
#ifdef OASIS_PEER70
        link->out_retired70=0;
#endif
        int written = finish(link, transfer, count, 0, USB_TRANSFER_BULK_OUT);
#ifdef OASIS_STAGE64
        o50(65,2,written,count);
#endif
        if (link->out_progress)
            SetEvent(link->out_progress);
        if (link->out_pending)
            EventModify(link->out_pending, 2U);
        if (written != (int)count) {
#ifdef OASIS_NOTIFY65
#ifdef OASIS_PEER70
            if (link->out_retired70) {
                o50(101,2,1,0);
                return -1;
            }
#endif
            /* CloseTransfer can return success after exhausting aborts.
             * No callback proof on this path. Retain event and storage. */
            link->out65 = 0;
            o50(81,2,1,0);
#endif
            return -1;
        }
        sent += count;
    }
    if (sent < size)
        report_deadline(link, USB_TRANSFER_BULK_OUT);
    return (int)sent;
}
#endif

static int accessory_product(uint32_t product)
{
    /* AOAv2 0x2d02/0x2d03 are audio-only and have no accessory data interface.
     * Accept only the four PIDs that officially expose accessory bulk endpoints. */
    return product == I30_AOA_DATA || product == I30_AOA_ADB_DATA ||
           product == I30_AOA_DATA_AUDIO || product == I30_AOA_DATA_AUDIO_ADB;
}

static int bulk_pair(const UsbInterface *interface, const uint8_t **input, const uint8_t **output)
{
    const uint8_t *in = 0, *out = 0;
    unsigned i, count;
    if (!interface || interface->size != sizeof(*interface) || interface->descriptor[0] != 9U ||
        interface->descriptor[1] != 4U || interface->descriptor[3] != 0U ||
        interface->descriptor[5] != USB_VENDOR_CLASS ||
        interface->descriptor[6] == USB_ADB_SUBCLASS)
        return 0;
    count = interface->descriptor[4];
    if (!count || count > USB_ENDPOINT_COUNT_MAX || !interface->endpoints)
        return 0;
    for (i = 0; i < count; ++i) {
        const UsbEndpoint *endpoint = &interface->endpoints[i];
        const uint8_t *desc = endpoint->descriptor;
        if (endpoint->size != sizeof(*endpoint) || desc[0] != 7U || desc[1] != 5U ||
            (desc[2] & 0x70U) || !(desc[2] & 0x0fU) || !le16(desc + 4))
            return 0;
        if ((desc[3] & 3U) != USB_BULK)
            continue;
        if (desc[2] & USB_IN) {
            if (in)
                return 0;
            in = desc;
        } else {
            if (out)
                return 0;
            out = desc;
        }
    }
    if (!in || !out)
        return 0;
    *input = in;
    *output = out;
    return 1;
}

static int interface_owned(const UsbDevice *info, const UsbInterface *interface)
{
    const UsbConfig *config = info->active;
    unsigned i;
    if (!config || config->size != sizeof(*config) || !config->interfaces ||
        !config->interface_count || config->interface_count > USB_INTERFACE_COUNT_MAX)
        return 0;
    for (i = 0; i < config->interface_count; ++i)
        if (&config->interfaces[i] == interface)
            return 1;
    return 0;
}

static const UsbInterface *accessory_interface(const UsbDevice *info)
{
    const UsbConfig *config = info->active;
    const UsbInterface *best = 0;
    const uint8_t *input, *output;
    unsigned i;
    if (!config || config->size != sizeof(*config) || !config->interfaces ||
        !config->interface_count || config->interface_count > USB_INTERFACE_COUNT_MAX)
        return 0;
    for (i = 0; i < config->interface_count; ++i) {
        const UsbInterface *candidate = &config->interfaces[i];
        if (candidate->size != sizeof(*candidate) || !bulk_pair(candidate, &input, &output))
            continue;
        /* AOA+ADB puts the accessory data interface before the ADB interface. */
        if (!best || candidate->descriptor[2] < best->descriptor[2])
            best = candidate;
    }
    return best;
}

static int negotiate(UsbLink *link, CE_HANDLE device, const UsbInterface *interface, int *accepted)
{
    const uint8_t *input = 0, *output = 0;
    uint16_t minor = 0;
    int success = 0;
    I30Link wire = {.context=link, .read=read_link, .write=write_link, .set_read_size=set_read_size};
#ifdef OASIS_PCM_WINDOW
    wire.read_pcm = read_pcm;
#endif
    if (!bulk_pair(interface, &input, &output) || !running(link->stop))
        return 0;
#ifdef OASIS_TAIL59
    link->packet59 = le16(input + 4);
#endif
    link->input = link->api->open_pipe(device, input);
    if (link->input) {
        /* A driver call can complete after the listener was cancelled. Close
         * the handles already obtained without claiming a new attachment. */
        if (!running(link->stop))
            goto close_input;
        link->output = link->api->open_pipe(device, output);
        if (link->output) {
            if (!running(link->stop))
                goto close_output;
            /* USBD owns attachment and removal separately from the AAP session result. */
            *accepted = 1;
            success = i30_aa_negotiate_version(&wire, &minor) == I30_WIRE_OK;
            link->read_size = sizeof(link->staged);
#ifdef I30_NATIVE_TLS
            if (success) {
                signal_status(I30_AA_VERSION);
                link->start = GetTickCount();
                link->timeout = USB_TLS_MS;
                link->stage = USB_STAGE_TLS;
                link->video = 0;
                wire.write = write_tls;
                wire.poll_read = poll_read;
                struct I30FieldDiag *diag = 0;
#ifdef I30_FIELD_DIAGNOSTICS
                diag = &link->diag;
#endif
                enum I30AuthResult result = i30_ce_authenticate(&wire, start_video, video_presented, diag);
#if defined(I30_VIDEO_BATCH_READ) || defined(OASIS_PCM_WINDOW)
#ifdef OASIS_OVERLAP64
                if (link->next_in) {
                    /* Shutdown cannot wait for a peer that already left. */
#ifdef OASIS_NOTIFY65
                    int drained = link->api->complete(link->next_in);
#ifdef OASIS_DUPLEX65
                    if (link->in65 && (!drained || WaitForSingleObject(link->in65->event,0)!=0)) {
                        link->in65 = 0;
                        drained = 0;
                        o50(81,1,1,0);
                    }
#endif
                    if (!link->api->close_transfer(link->next_in) || !drained) {
#else
                    if (!link->api->close_transfer(link->next_in)) {
#endif
                        link->batch = 0; /* quarantine if cancellation failed */
                        OutputDebugStringW(L"O64 IN cancellation failed.\r\n");
                    }
                    link->next_in = 0;
                }
#endif
                if (link->batch)
                    LocalFree(link->batch);
                link->batch = 0;
#endif
#ifdef OASIS_NOTIFY65
#ifdef OASIS_DUPLEX65
                if (link->in65) {
                    int closed = CloseHandle(link->in65->event);
                    int freed = !LocalFree(link->in65);
                    link->in65 = 0;
                    o50(81,1,0,!closed || !freed);
                }
#endif
                if (link->out65) {
                    int closed = CloseHandle(link->out65->event);
                    int freed = !LocalFree(link->out65);
                    link->out65 = 0;
                    o50(81,2,0,!closed || !freed);
                }
#endif
                USB_FIELD(link, "usb_auth_end", result, link->stage);
#if I30_AA_DIAGNOSTICS
                OutputDebugStringW(L"I30_AA_DIAG event=authentication_session_returned\r\n");
                aa_diag_number(L"I30_AA_DIAG guest_tick=", GetTickCount());
                aa_diag_number(L"I30_AA_DIAG auth_result=", (unsigned)result);
#endif
                if (result == I30_AUTH_CONFIG)
                    signal_status(I30_AA_AUTH_REQUIRED);
                else if (result == I30_AUTH_PHONE_REFUSED)
                    signal_status(I30_AA_APPROVAL);
                else if (result == I30_AUTH_FAILED)
                    signal_status(I30_AA_AUTH_FAILED);
                else if (result == I30_AUTH_MEDIA_FAILED ||
                         (link->video && running(link->video)))
                    signal_status(I30_AA_MEDIA_FAILED);
                if (link->video) {
#if I30_AA_DIAGNOSTICS
                    aa_diag_number(L"I30_AA_DIAG video_active_before_reset=", running(link->video));
#endif
                    EventModify(link->video, 2U); /* EVENT_RESET */
                    CloseHandle(link->video);
                }
            }
#endif
close_output:
#if I30_AA_DIAGNOSTICS
            OutputDebugStringW(L"I30_AA_DIAG event=usb_accessory_close_output_pipe\r\n");
#endif
            if (!link->api->close_pipe(link->output)) {
                USB_FIELD(link, "usb_pipe_close_failed", USB_TRANSFER_BULK_OUT, link->stage);
                success = 0;
            }
        } else {
            USB_FIELD(link, "usb_pipe_open_failed", USB_TRANSFER_BULK_OUT, link->stage);
        }
close_input:
#ifdef OASIS_POLL86
        release86(link);
#endif
        if (!link->api->close_pipe(link->input)) {
            USB_FIELD(link, "usb_pipe_close_failed", USB_TRANSFER_BULK_IN, link->stage);
            success = 0;
        }
    } else {
        USB_FIELD(link, "usb_pipe_open_failed", USB_TRANSFER_BULK_IN, link->stage);
    }
    return success;
}

static int no_storage(const UsbDevice *info)
{
    const UsbConfig *config = info->active;
    unsigned i;
    if (info->descriptor[4] == USB_MASS_STORAGE || !config ||
        config->size != sizeof(*config) || !config->interfaces ||
        !config->interface_count || config->interface_count > USB_INTERFACE_COUNT_MAX)
        return 0;
    for (i = 0; i < config->interface_count; ++i)
        if (config->interfaces[i].size != sizeof(UsbInterface) ||
            config->interfaces[i].descriptor[5] == USB_MASS_STORAGE)
            return 0;
    return 1;
}

int USBDeviceAttach(CE_HANDLE device, const UsbFunctions *api, const UsbInterface *interface,
                    const CE_WCHAR *driver, int *accepted, const CeUsbDriverSettings *settings, uint32_t unused)
{
    const UsbDevice *info;
    uint32_t vendor, product;
    UsbLink link = {0};
    (void)driver;
    (void)settings;
    (void)unused;
    if (!accepted)
        return 0;
    *accepted = 0;
    if (!device || !api || api->size != 0xacU || !api->device_info || !api->vendor_transfer ||
        !api->open_pipe || !api->close_pipe || !api->bulk_transfer || !api->complete ||
        !api->status || !api->close_transfer)
        return 0;
    info = api->device_info(device);
    if (!info || info->size != sizeof(*info) || info->descriptor[0] != 18U || info->descriptor[1] != 1U)
        return 0;
    vendor = le16(info->descriptor + 8);
    product = le16(info->descriptor + 10);
    link.stop = session_event(I30_AA_GATE);
    if (!link.stop)
        return 0;
    link.api = api;
    link.start = GetTickCount();
    link.timeout = USB_VERSION_MS;
    link.stage = USB_STAGE_VERSION;
    link.out_pending = link.out_progress = 0;
    link.read_size = I30_VERSION_FRAME_MIN;
    link.offset = link.used = 0;
#ifdef OASIS_BORROW83
    link.borrowed83 = 0;
#endif
    link.set_read_size = 0;
#if I30_AA_DIAGNOSTICS
    link.diag_transfer_count[USB_TRANSFER_CONTROL] = 0;
    link.diag_transfer_count[USB_TRANSFER_BULK_IN] = 0;
    link.diag_transfer_count[USB_TRANSFER_BULK_OUT] = 0;
#endif
#ifdef I30_NATIVE_TLS
    link.poll = 0;
    link.resident = 0;
#endif
    if (running(link.stop) && vendor == I30_SAMSUNG && product == I30_SAMSUNG_MTP &&
        !interface && no_storage(info)) {
        *accepted = start_accessory(&link, device);
    } else if (running(link.stop) && vendor == I30_GOOGLE && accessory_product(product) &&
               interface && interface_owned(info, interface)) {
        const UsbInterface *data = accessory_interface(info);
        if (data) {
#ifdef OASIS_SINGLE_ATTACH27
            /* A composite callback may be our only route to the AOA data
             * pair. Serialize owners, not interface numbers. Never wait in
             * a competing callback or publish a failure over the owner. */
            CE_HANDLE owner = CreateEventW(0, 1, 0, L"I30.GD13MY.061.AccessoryOwner27");
            if (!owner || GetLastError() == EVENT_ALREADY_EXISTS || !running(link.stop)) {
                if (owner)
                    CloseHandle(owner);
                CloseHandle(link.stop);
                return 0;
            }
#endif
#ifdef I30_FIELD_DIAGNOSTICS
            i30_field_open(&link.diag);
            /* Keep composite callbacks distinct from the selected AOA data pipes. */
            USB_FIELD(&link, "usb_accessory_open", interface->descriptor[2], data->descriptor[2]);
#endif
            link.out_pending = session_event(I30_AA_OUT_PENDING);
            link.out_progress = open_session_event(I30_AA_OUT_PROGRESS, 0);
#if I30_AA_DIAGNOSTICS
            aa_diag_number(L"I30_AA_DIAG usb_accessory_attach_tick=", GetTickCount());
#endif
            signal_status(I30_AA_SWITCH);
            int success = negotiate(&link, device, data, accepted);
            USB_FIELD(&link, "usb_accessory_end", success, link.stage);
#ifdef I30_FIELD_DIAGNOSTICS
            i30_field_close(&link.diag);
#endif
            /* The version listener may stop while closing a pipe or opening
             * the Ready event. Recheck before authorizing its handoff. */
            CE_HANDLE version_gate = link.stage == USB_STAGE_VERSION ? link.stop : 0;
            if (!success) {
                signal_status(I30_AA_FAILURE);
            } else {
                enum StatusPublication ready = signal_status_while_running(I30_AA_READY, version_gate);
                if (ready == STATUS_FAILED)
                    OutputDebugStringW(L"i30 CE USB could not publish Ready.\r\n");
                if (version_gate && ready != STATUS_PUBLISHED)
                    signal_status(I30_AA_FAILURE);
            }
            if (link.out_progress)
                CloseHandle(link.out_progress);
            if (link.out_pending)
                CloseHandle(link.out_pending);
#ifdef OASIS_SINGLE_ATTACH27
            CloseHandle(owner);
#endif
        }
    }
#if I30_AA_DIAGNOSTICS
    OutputDebugStringW(L"I30_AA_DIAG event=usb_device_attach_return\r\n");
    aa_diag_number(L"I30_AA_DIAG guest_tick=", GetTickCount());
    aa_diag_number(L"I30_AA_DIAG accepted=", *accepted != 0);
    aa_diag_number(L"I30_AA_DIAG stage=", link.stage);
#endif
    CloseHandle(link.stop);
    return *accepted;
}
