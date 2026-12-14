/* Two projection listeners in the same ARM process. Model retained
 * registration keys and a late detach without any real registry or USB. */
#include "../src/ce/ce_aa_usb_session.c"

#define CANCEL ((CE_HANDLE)100)
#define DRAIN ((CE_HANDLE)99)
#define COUNT(a) (sizeof(a)/sizeof(a[0]))
static unsigned bad, keys, existing, fail_at, failed, retained;
static unsigned created, closed, gate_stopped, draining, waited, draining_handle;
static unsigned seen, released, removed, deletes_denied, sleeps, reports, polls;
static const unsigned replies[] = {PROJECTION_SWITCH, PROJECTION_VERSION, PROJECTION_MEDIA,
                                   PROJECTION_READY, PROJECTION_CANCEL};
static const enum I30UsbProjectionStatus states[] = {I30_USB_WAITING, I30_USB_CONNECTING,
    I30_USB_AUTHENTICATING, I30_USB_MEDIA, I30_USB_RECONNECT};

CE_HANDLE CreateEventW(void *sa, int manual, int initial, const CE_WCHAR *name)
{
    if (sa || !manual || initial || !name || draining_handle) bad = 1;
    if (draining) {
        if (created) bad = 1;
        draining_handle = 1;
        return DRAIN;
    }
    return (CE_HANDLE)++created;
}
uint32_t GetLastError(void) { return draining_handle ? WIN_ALREADY_EXISTS : 0; }
uint32_t GetFileAttributesW(const CE_WCHAR *name) { return UINT32_MAX; }
int CloseHandle(CE_HANDLE event)
{
    if (event == DRAIN) {
        if (!draining_handle || !draining) bad = 1;
        draining_handle = 0;
        return 1;
    }
    if (!gate_stopped || !event || (unsigned)event > created || (closed & (1U << (unsigned)event))) bad = 1;
    closed |= 1U << (unsigned)event;
    return 1;
}
void OutputDebugStringW(const CE_WCHAR *s) {}
void Sleep(uint32_t ms)
{
    if (ms != 50 || !gate_stopped) bad = 1;
    ++sleeps;
}
int EventModify(CE_HANDLE event, uint32_t action)
{
    if (action == 2 && !gate_stopped && event != DRAIN && !failed) return 1;
    if (event != (CE_HANDLE)1 || action != 3 || gate_stopped) bad = 1;
    gate_stopped = 1;
    return 1;
}
uint32_t WaitForSingleObject(CE_HANDLE event, uint32_t ms)
{
    if (event == DRAIN && !ms && draining_handle) return 0;
    if (event != CANCEL || draining_handle) bad = 1;
    if (ms) {
        if (ms != 25 || !draining || seen) bad = 1;
        else --draining;
        ++waited;
    }
    return WIN_WAIT_TIMEOUT;
}
uint32_t WaitForMultipleObjects(uint32_t n, const CE_HANDLE *events, int all, uint32_t timeout)
{
    if (failed || n != PROJECTION_SIGNAL_COUNT || events[0] != CANCEL || all ||
        timeout != UINT32_MAX || polls >= COUNT(replies)) {
        bad = 1;
        return PROJECTION_CANCEL;
    }
    return replies[polls++];
}
static unsigned bit(const CE_WCHAR *path)
{
    for (unsigned i=0; i<COUNT(client_keys); ++i)
        if (client_keys[i] == path) return 1U << i;
    bad = 1;
    return 0;
}

int32_t RegCreateKeyExW(CE_HANDLE root, const CE_WCHAR *path, uint32_t reserved, CE_WCHAR *cls,
                        uint32_t opts, uint32_t access, void *security, CE_HANDLE *key, uint32_t *disp)
{
    unsigned b = bit(path);
    if (!b || root != HKLM || (seen & b) || gate_stopped || draining || seen != released) bad = 1;
    *disp = keys & b ? 2U : REG_CREATED_NEW_KEY;
    keys |= b;
    seen |= b;
    *key = (CE_HANDLE)b;
    return 0;
}
int32_t RegSetValueExW(CE_HANDLE key, const CE_WCHAR *name, uint32_t r,
                       uint32_t type, const void *value, uint32_t length)
{
    if (!(seen & (unsigned)key) || type != REG_SZ || length != sizeof(I30_AA_DRIVER_PATH)) bad = 1;
    return 0;
}
int32_t RegCloseKey(CE_HANDLE key)
{
    unsigned b = (unsigned)key;
    if ((released & b) || !(seen & b)) bad = 1;
    released |= b;
    if (b != fail_at) return 0;
    failed = 1;
    return WIN_ACCESS_DENIED;
}
int32_t RegDeleteKeyW(CE_HANDLE root, const CE_WCHAR *path)
{
    unsigned b = bit(path);
    if (root != HKLM || !gate_stopped || !(keys & b) || (existing & b) || (removed & b)) bad = 1;
    if (b == retained) {
        ++deletes_denied;
        return WIN_ACCESS_DENIED;
    }
    keys &= ~b;
    removed |= b;
    return 0;
}
static void report(void *ctx, enum I30UsbProjectionStatus state)
{
    if (failed || reports >= COUNT(states) || state != states[reports]) bad = 1;
    ++reports;
}

static int listen_once(unsigned fault, unsigned keep)
{
    existing = keys;
    fail_at = fault;
    retained = keep;
    created = closed = gate_stopped = waited = draining_handle = 0;
    seen = released = removed = deletes_denied = sleeps = reports = polls = failed = 0;
    const CE_WCHAR *result = i30_usb_project(CANCEL, report, 0);
    unsigned expected = fault ? (fault<<1)-1 : (1U<<COUNT(client_keys))-1;
    return bad || !result || !gate_stopped || created != 10 || closed != 2046 ||
           seen != expected || released != seen || keys != (existing | keep) ||
           removed != (seen & ~(existing | keep)) || sleeps != (keep ? 3U : 0U) ||
           deletes_denied != (keep ? 4U : 0U) || draining || draining_handle ||
           (fault ? (!failed || reports || polls || waited) :
                    (failed || reports != COUNT(states) || polls != COUNT(replies) || waited != 2));
}

int exercise(void)
{
    /* Fail closing a new AOA key, then a reused key. The first failure
     * persists through all four bounded deletion attempts. */
    keys = (1U<<0) | (1U<<4);
    if (listen_once(1U<<2,1U<<2)) return 1;
    draining = 2;
    if (listen_once(0,0)) return 2;
    if (listen_once(1U<<4,0)) return 3;
    draining = 2;
    if (listen_once(0,0)) return 4;
    return 0;
}
