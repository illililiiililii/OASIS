/* ARM listener fixture. Cancel during event setup, a registry call or final publish.
 * No real USB, system registry, or GUI. */
#include "../src/ce/ce_aa_usb_session.c"

#define CANCEL ((CE_HANDLE)100)
#define GATE ((CE_HANDLE)1)
#define KEY_COUNT (sizeof(client_keys)/sizeof(client_keys[0]))
static unsigned stage, cancel_at, events, closed, opened, written, removed, released;
static unsigned stopped, reports, waits, bad;
static const unsigned inherited = (1U << 2) | (1U << 4);
enum LegacyCase { PROJECTION_ONLY, LEGACY_LIVE, CANCEL_AT_WAIT, CANCEL_AT_CLEANUP, CANCEL_AND_CLEANUP_FAIL,
                  WAIT_ERROR_AT_STATUS, WAIT_ERROR_AT_CLEANUP, MULTI_WAIT_ERROR_THEN_CANCEL };
static enum LegacyCase legacy;
static unsigned result_index;

CE_HANDLE CreateEventW(void *sa, int manual, int initial, const CE_WCHAR *name)
{
    if (sa || !manual || initial || !name) bad = 1;
    if (!events) ++stage;
    return (CE_HANDLE)++events;
}
uint32_t GetLastError(void) { return 0; }
uint32_t GetFileAttributesW(const CE_WCHAR *name) { return UINT32_MAX; }
int CloseHandle(CE_HANDLE h)
{
    if (!stopped || !h || (unsigned)h > events || (closed & (1U << (unsigned)h))) bad = 1;
    closed |= 1U << (unsigned)h;
    return 1;
}
void Sleep(uint32_t ms) { bad = 1; }
void OutputDebugStringW(const CE_WCHAR *msg) {}
int EventModify(CE_HANDLE h, uint32_t action)
{
    if (h != GATE || action != 3U || stopped) bad = 1;
    stopped = 1;
    return 1;
}
uint32_t WaitForSingleObject(CE_HANDLE h, uint32_t ms)
{
    if (h != CANCEL || ms) bad = 1;
    if (stage < cancel_at)
        return WIN_WAIT_TIMEOUT;
    return legacy == WAIT_ERROR_AT_STATUS || legacy == WAIT_ERROR_AT_CLEANUP ? UINT32_MAX : 0;
}
uint32_t WaitForMultipleObjects(uint32_t n, const CE_HANDLE *h, int all, uint32_t ms)
{
    ++waits;
    if (legacy) {
        if (n != 3 || h[0] != (CE_HANDLE)3 || h[1] != (CE_HANDLE)4 || h[2] != CANCEL ||
            all || ms != 35000) bad = 1;
        if (legacy == CANCEL_AT_WAIT || legacy == WAIT_ERROR_AT_STATUS)
            cancel_at = stage;
        if (legacy == MULTI_WAIT_ERROR_THEN_CANCEL)
            return UINT32_MAX;
        return result_index;
    }
    if (n != PROJECTION_SIGNAL_COUNT || h[0] != CANCEL || all || ms != UINT32_MAX) bad = 1;
    return PROJECTION_CANCEL;
}
static unsigned index_of(const CE_WCHAR *name)
{
    for (unsigned i = 0; i < KEY_COUNT; ++i)
        if (client_keys[i] == name) return i;
    bad = 1;
    return 0;
}
int32_t RegCreateKeyExW(CE_HANDLE parent, const CE_WCHAR *path, uint32_t reserved,
                        CE_WCHAR *cls, uint32_t opts, uint32_t access, void *security,
                        CE_HANDLE *key, uint32_t *disposition)
{
    unsigned i = index_of(path);
    if (parent != HKLM || stage >= cancel_at || stopped) bad = 1;
    opened |= 1U << i;
    *disposition = inherited & (1U << i) ? 2U : REG_CREATED_NEW_KEY;
    *key = (CE_HANDLE)(i + 1);
    ++stage;
    return 0;
}
int32_t RegSetValueExW(CE_HANDLE key, const CE_WCHAR *name, uint32_t r,
                       uint32_t type, const void *value, uint32_t length)
{
    if (stage >= cancel_at || stopped || type != REG_SZ || length != sizeof(I30_AA_DRIVER_PATH)) bad = 1;
    written |= 1U << ((unsigned)key - 1);
    ++stage;
    return 0;
}
int32_t RegCloseKey(CE_HANDLE key)
{
    released |= 1U << ((unsigned)key - 1);
    return 0;
}
int32_t RegDeleteKeyW(CE_HANDLE parent, const CE_WCHAR *name)
{
    unsigned mask = 1U << index_of(name);
    if (parent != HKLM || !stopped || (removed & mask) || (inherited & mask)) bad = 1;
    removed |= mask;
    if (legacy == CANCEL_AT_CLEANUP || legacy == CANCEL_AND_CLEANUP_FAIL ||
        legacy == WAIT_ERROR_AT_CLEANUP || legacy == MULTI_WAIT_ERROR_THEN_CANCEL)
        cancel_at = stage;
    return legacy == CANCEL_AND_CLEANUP_FAIL ? 50 : 0;
}
static void report(void *ctx, enum I30UsbProjectionStatus state)
{
    if (state != I30_USB_WAITING || stage >= cancel_at || stopped) bad = 1;
    ++reports;
}

static void reset_fixture(void)
{
    stage = events = closed = opened = released = written = removed = stopped = reports = waits = bad = 0;
}

static int text_is(const CE_WCHAR *a, const CE_WCHAR *b)
{
    while (*a && *a == *b) {
        ++a;
        ++b;
    }
    return *a == *b;
}

static int legacy_wait(enum LegacyCase step, unsigned signal)
{
    legacy = step;
    result_index = signal;
    cancel_at = UINT32_MAX;
    reset_fixture();
    const CE_WCHAR *result = i30_usb_listen(I30_USB_TEST, CANCEL);
    if (bad || !stopped || closed != (2U << events) - 2 || waits != 1 ||
        released != opened || removed != (opened & ~inherited))
        return 0;
    if (step == CANCEL_AND_CLEANUP_FAIL)
        return text_is(result, L"USB test ended, but the listener did not shut down cleanly.");
    if (step == WAIT_ERROR_AT_STATUS || step == WAIT_ERROR_AT_CLEANUP || step == MULTI_WAIT_ERROR_THEN_CANCEL)
        return text_is(result, L"The USB connection test could not wait for the phone.");
    if (step != LEGACY_LIVE)
        return text_is(result, L"Android Auto projection closed.");
    return text_is(result, signal == 0 ? L"Phone answered the Android Auto version request.\r\nProjection setup is pending." :
                                        L"USB accessory found, but the version request failed.");
}

int exercise(void)
{
    for (cancel_at = 1; cancel_at <= 2*KEY_COUNT + 1; ++cancel_at) {
        reset_fixture();
        i30_usb_project(CANCEL, report, 0);
        unsigned active = cancel_at > 2*KEY_COUNT;
        if (bad || !stopped || closed != (2U << events) - 2 ||
            released != opened || removed != (opened & ~inherited) ||
            reports != active || waits != active ||
            stage != (active ? 2*KEY_COUNT : cancel_at) ||
            (active && written != (1U << KEY_COUNT) - 2)) return cancel_at;
    }
    for (unsigned signal = 0; signal <= 1; ++signal) {
        if (!legacy_wait(LEGACY_LIVE, signal) || !legacy_wait(CANCEL_AT_WAIT, signal) ||
            !legacy_wait(CANCEL_AT_CLEANUP, signal) || !legacy_wait(CANCEL_AND_CLEANUP_FAIL, signal) ||
            !legacy_wait(WAIT_ERROR_AT_STATUS, signal) || !legacy_wait(WAIT_ERROR_AT_CLEANUP, signal) ||
            !legacy_wait(MULTI_WAIT_ERROR_THEN_CANCEL, signal) || !legacy_wait(LEGACY_LIVE, signal))
            return 20 + signal;
    }
    return 0;
}
