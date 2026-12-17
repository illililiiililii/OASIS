#include "ce_aa_usb.h"
#include "ce_aa_usb_session.h"
#include "ce_startup_pref.h"

#define WIDE_STRING_(text) L##text
#define WIDE_STRING(text) WIDE_STRING_(text)

int32_t RegCreateKeyExW(CE_HANDLE, const CE_WCHAR *, uint32_t, CE_WCHAR *, uint32_t,
                       uint32_t, void *, CE_HANDLE *, uint32_t *);
int32_t RegSetValueExW(CE_HANDLE, const CE_WCHAR *, uint32_t, uint32_t, const void *, uint32_t);
int32_t RegCloseKey(CE_HANDLE);
int32_t RegDeleteKeyW(CE_HANDLE, const CE_WCHAR *);
uint32_t GetLastError(void);
uint32_t GetFileAttributesW(const CE_WCHAR *);
uint32_t WaitForMultipleObjects(uint32_t, const CE_HANDLE *, int, uint32_t);

enum { WIN_FILE_NOT_FOUND = 2, WIN_PATH_NOT_FOUND = 3, WIN_ACCESS_DENIED = 5,
       WIN_ALREADY_EXISTS = 183, WIN_WAIT_TIMEOUT = 258, REG_CREATED_NEW_KEY = 1, REG_SZ = 1 };
#define HKLM ((CE_HANDLE)0x80000002U)

static const CE_WCHAR autostart[] = WIDE_STRING(I30_USB_STARTUP_PREF);
int i30_usb_file_exists(const CE_WCHAR *path)
{
    uint32_t attrs = GetFileAttributesW(path);
    return attrs != 0xffffffffU && !(attrs & 0x10U);
}
/* The legacy automatic listener can outlive a settings change. Do not
 * return success if we observe that the user or safe mode revoked it. */
int i30_usb_safe_marker_absent(void)
{
    /* A directory, inaccessible marker or missing mount must inhibit automatic startup. */
    return GetFileAttributesW(WIDE_STRING(I30_SAFE_MODE_PREF)) == 0xffffffffU &&
           GetLastError() == WIN_FILE_NOT_FOUND;
}

static int automatic_enabled(void)
{
    return i30_usb_file_exists(autostart) &&
           i30_usb_safe_marker_absent();
}

/* GD13MY .061 USB host groups are decimal VID_PID, device class, interface class. */
#define LOAD_CLIENTS L"Drivers\\USB\\LoadClients\\"
static const CE_WCHAR *const client_keys[] = {
    L"Drivers\\USB\\ClientDrivers\\" I30_AA_DRIVER_ID,
    LOAD_CLIENTS L"6353_11520\\Default\\255\\" I30_AA_DRIVER_ID,
    LOAD_CLIENTS L"6353_11521\\Default\\255\\" I30_AA_DRIVER_ID,
    LOAD_CLIENTS L"6353_11524\\Default\\255\\" I30_AA_DRIVER_ID,
    LOAD_CLIENTS L"6353_11525\\Default\\255\\" I30_AA_DRIVER_ID,
    LOAD_CLIENTS L"1256_26720\\Default\\Default\\" I30_AA_DRIVER_ID,
};

static CE_HANDLE new_event(const CE_WCHAR *name)
{
    CE_HANDLE event = CreateEventW(0, 1, 0, name);
    if (event && GetLastError() == WIN_ALREADY_EXISTS) {
        CloseHandle(event);
        return 0;
    }
    return event;
}

/* The transport can still hold the signaled stop gate after the old menu
 * has exited. Wait only on the projection worker, never reset that gate or
 * reuse its phase events. A live owner (including a competing restart) wins. */
static CE_HANDLE projection_gate(CE_HANDLE cancel)
{
    for (unsigned attempt = 0; attempt <= 40; ++attempt) {
        if (WaitForSingleObject(cancel, 0) != WIN_WAIT_TIMEOUT)
            return 0;
        CE_HANDLE gate = CreateEventW(0, 1, 0, I30_AA_GATE);
        if (!gate || GetLastError() != WIN_ALREADY_EXISTS)
            return gate;
        const int draining = WaitForSingleObject(gate, 0) == 0;
        /* Drop our reference before waiting so the old object can disappear. */
        if (!CloseHandle(gate) || !draining || attempt == 40 ||
            WaitForSingleObject(cancel, 25) != WIN_WAIT_TIMEOUT)
            return 0;
    }
    return 0;
}

/* The UI can be dismissed while the worker is creating events or keys.
 * A cancelled listener must stop publishing new attach routes. Treat an
 * invalid cancellation handle as a stop, just like projection_gate. */
static int listener_active(CE_HANDLE cancel)
{
    return !cancel || WaitForSingleObject(cancel, 0) == WIN_WAIT_TIMEOUT;
}

static int register_clients(uint32_t *created, CE_HANDLE cancel)
{
    for (unsigned i = 0; i < sizeof(client_keys) / sizeof(client_keys[0]); ++i) {
        CE_HANDLE key;
        uint32_t disposition;
        if (!listener_active(cancel))
            return 0;
        int status = RegCreateKeyExW(HKLM, client_keys[i], 0, 0, 0, 0, 0, &key, &disposition);
        if (status)
            return 0;
        /* A listener that exited abnormally can leave our keys behind. Reuse
         * them instead of refusing every later attach. Remember exactly which
         * keys this run created; a count cannot express a gap in the list. */
        if (disposition == REG_CREATED_NEW_KEY)
            *created |= 1U << i;
        const int active = !i || listener_active(cancel);
        if (i && active)
            status = RegSetValueExW(key, L"DLL", 0, REG_SZ, I30_AA_DRIVER_PATH,
                                    sizeof(I30_AA_DRIVER_PATH));
        /* Close exactly once, even after cancellation or a failed write.
         * An uncertain close must not publish the next route or handoff. */
        const int32_t close_status = RegCloseKey(key);
        if (!active || status || close_status)
            return 0;
    }
    return 1;
}

static int unregister_client(const CE_WCHAR *path)
{
    for (unsigned attempt = 0; attempt < 4; ++attempt) {
        int32_t result = RegDeleteKeyW(HKLM, path);
        if (!result || result == WIN_FILE_NOT_FOUND || result == WIN_PATH_NOT_FOUND)
            return 1;
        if (result != WIN_ACCESS_DENIED || attempt == 3)
            return 0;
        /* A client that is detaching can briefly retain the temporary key. */
        Sleep(50);
    }
    return 0;
}

enum { PROJECTION_CANCEL, PROJECTION_SWITCH, PROJECTION_VERSION, PROJECTION_MEDIA,
       PROJECTION_AUTH, PROJECTION_APPROVAL, PROJECTION_AUTH_FAILED, PROJECTION_MEDIA_FAILED,
       PROJECTION_FAILURE, PROJECTION_READY, PROJECTION_SIGNAL_COUNT };

static int projection_wait_active(CE_HANDLE cancel, I30UsbStatus report, void *context)
{
    const uint32_t wait = WaitForSingleObject(cancel, 0);
    if (wait == WIN_WAIT_TIMEOUT)
        return 1;
    if (wait != 0)
        report(context, I30_USB_UNAVAILABLE);
    return 0;
}

static void wait_for_projection(const CE_HANDLE *events, I30UsbStatus report, void *context)
{
    static const enum I30UsbProjectionStatus states[] = {
        I30_USB_UNAVAILABLE, I30_USB_CONNECTING, I30_USB_AUTHENTICATING, I30_USB_MEDIA,
        I30_USB_AUTH_REQUIRED, I30_USB_APPROVAL, I30_USB_AUTH_FAILED, I30_USB_MEDIA_FAILED,
        I30_USB_VERSION_FAILED, I30_USB_RECONNECT
    };
    enum I30UsbProjectionStatus status = I30_USB_WAITING;
    CE_HANDLE cancel = events[PROJECTION_CANCEL];
    report(context, status);
    for (;;) {
        unsigned result = WaitForMultipleObjects(PROJECTION_SIGNAL_COUNT, events, 0, 0xffffffffU);
        if (result == PROJECTION_CANCEL || !projection_wait_active(cancel, report, context))
            return;
        const int reset = result < PROJECTION_SIGNAL_COUNT && EventModify(events[result], 2U); /* EVENT_RESET */
        /* A stop may arrive after the wait completes or during the reset. */
        if (!projection_wait_active(cancel, report, context))
            return;
        if (!reset) {
            report(context, I30_USB_UNAVAILABLE);
            return;
        }
        /* The legacy USB test reports READY after any successful version exchange. */
        if (result == PROJECTION_READY && (status == I30_USB_AUTH_REQUIRED || status == I30_USB_APPROVAL ||
            status == I30_USB_AUTH_FAILED || status == I30_USB_MEDIA_FAILED))
            continue;
        status = states[result];
        report(context, status);
    }
}

static const CE_WCHAR test_closed[] = L"Android Auto projection closed.";
static const CE_WCHAR test_wait_error[] = L"The USB connection test could not wait for the phone.";

static const CE_WCHAR *test_cancel_result(CE_HANDLE cancel)
{
    if (!cancel)
        return 0;
    const uint32_t wait = WaitForSingleObject(cancel, 0);
    if (wait == WIN_WAIT_TIMEOUT)
        return 0;
    return wait == 0 ? test_closed : test_wait_error;
}

static const CE_WCHAR *listen(enum I30UsbListenMode mode, CE_HANDLE cancel,
                             I30UsbStatus report, void *context)
{
    static const CE_WCHAR *const phase_names[] = {I30_AA_VERSION, I30_AA_MEDIA, I30_AA_AUTH_REQUIRED,
        I30_AA_APPROVAL, I30_AA_AUTH_FAILED, I30_AA_MEDIA_FAILED};
    CE_HANDLE gate, switching, signals[3];
    CE_HANDLE events[PROJECTION_SIGNAL_COUNT];
    unsigned opened = 0;
    const CE_WCHAR *message = L"Could not create the USB test session.";
    const int automatic = mode == I30_USB_AUTOSTART;
    const uint32_t wait_ms = automatic ? 1000 : 35000;
    uint32_t created = 0;
    int clean;
    if (automatic && !automatic_enabled())
        return L"Android Auto auto-connect stopped.";
    gate = report && cancel ? projection_gate(cancel) : new_event(I30_AA_GATE);
    if (!gate)
        return L"A USB connection test is already running.";
    switching = new_event(I30_AA_SWITCH);
    signals[0] = new_event(I30_AA_READY);
    signals[1] = new_event(I30_AA_FAILURE);
    signals[2] = cancel;
    if (report) {
        events[PROJECTION_CANCEL] = cancel;
        events[PROJECTION_SWITCH] = switching;
        events[PROJECTION_FAILURE] = signals[1];
        events[PROJECTION_READY] = signals[0];
        for (; opened < sizeof(phase_names) / sizeof(phase_names[0]); ++opened) {
            events[PROJECTION_VERSION + opened] = new_event(phase_names[opened]);
            if (!events[PROJECTION_VERSION + opened])
                break;
        }
    }
    if (switching && signals[0] && signals[1] &&
        (!report || (cancel && opened == sizeof(phase_names) / sizeof(phase_names[0])))) {
        message = L"Could not register the USB test driver.";
        if ((!automatic || automatic_enabled()) &&
            register_clients(&created, cancel) && listener_active(cancel) &&
            (!automatic || automatic_enabled())) {
            OutputDebugStringW(L"i30 USB attach ready. Connect Samsung phone.\r\n");
            if (report) {
                wait_for_projection(events, report, context);
                message = L"Android Auto projection listener stopped.";
            } else do {
                const unsigned signal_count = cancel ? 3 : 2;
                uint32_t result = WaitForMultipleObjects(signal_count, signals, 0, wait_ms);
                if (result >= signal_count && result != WIN_WAIT_TIMEOUT) {
                    message = test_wait_error;
                    break;
                }
                const CE_WCHAR *cancel_result = result == 2 ? test_closed : test_cancel_result(cancel);
                if (cancel_result) {
                    message = cancel_result;
                    break;
                }
                if (result <= 1U) {
                    message = result == 0U ?
                        L"Phone answered the Android Auto version request.\r\nProjection setup is pending." :
                        L"USB accessory found, but the version request failed.";
                    if (automatic) {
                        if (!EventModify(signals[result], 2U)) { /* EVENT_RESET */
                            message = L"The Android Auto USB status event could not be reset.";
                            break;
                        }
                        OutputDebugStringW(message);
                        OutputDebugStringW(L"\r\n");
                        if (automatic && result == 0U)
                            break; /* Hand off only after the listener has released its temporary USB driver. */
                    }
                } else if (!automatic) {
                    message = WaitForSingleObject(switching, 0) == 0U ?
                        L"The phone did not reappear in USB accessory mode." :
                        L"No supported phone attached. Unplug and connect after starting the test.";
                }
            } while (automatic && automatic_enabled());
        }
    }
    clean = SetEvent(gate) != 0;
    for (unsigned i = sizeof(client_keys) / sizeof(client_keys[0]); i; ) {
        --i;
        if (created & (1U << i))
            clean = unregister_client(client_keys[i]) && clean;
    }
    while (opened)
        clean = CloseHandle(events[PROJECTION_VERSION + --opened]) && clean;
    if (signals[1])
        clean = CloseHandle(signals[1]) && clean;
    if (signals[0])
        clean = CloseHandle(signals[0]) && clean;
    if (switching)
        clean = CloseHandle(switching) && clean;
    if (!CloseHandle(gate) || !clean)
        return L"USB test ended, but the listener did not shut down cleanly.";
    if (automatic && !automatic_enabled())
        return L"Android Auto auto-connect stopped.";
    if (!report && message != test_closed && message != test_wait_error) {
        const CE_WCHAR *cancel_result = test_cancel_result(cancel);
        if (cancel_result)
            return cancel_result;
    }
    return message;
}

const CE_WCHAR *i30_usb_listen(enum I30UsbListenMode mode, CE_HANDLE cancel)
{
    return listen(mode, cancel, 0, 0);
}

const CE_WCHAR *i30_usb_project(CE_HANDLE cancel, I30UsbStatus report, void *context)
{
    return listen(I30_USB_PROJECTION, cancel, report, context);
}

