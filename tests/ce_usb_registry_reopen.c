/* Exercise the actual WinCE listener across partial registration and a restart.
 * The registry and named event handles live only in the ARM test process. */
#include "../src/ce/ce_aa_usb_session.c"

enum Fault { NONE, CREATE_FAIL, WRITE_FAIL, CLOSE_FAIL, WRITE_AND_DELETE_FAIL };
enum { KEY_COUNT = sizeof(client_keys) / sizeof(client_keys[0]), FAULT_KEY = 3 };
static const unsigned all_keys = (1U << KEY_COUNT) - 1;
static unsigned present, created, opened, written, close_attempts, deleted, last_deleted, delete_attempts, delays;
static unsigned event_count, closed_events, stopped, waits, invalid;
static enum Fault fault;

static unsigned index_of(const CE_WCHAR *path)
{
    for (unsigned i = 0; i < KEY_COUNT; ++i)
        if (path == client_keys[i])
            return i;
    ++invalid;
    return 0;
}

CE_HANDLE CreateEventW(void *security, int manual, int initial, const CE_WCHAR *name)
{
    if (security || !manual || initial || !name || stopped || event_count >= 4)
        ++invalid;
    return (CE_HANDLE)(uintptr_t)++event_count;
}

uint32_t GetLastError(void) { return 0; }
uint32_t GetFileAttributesW(const CE_WCHAR *path) { (void)path; return UINT32_MAX; }

int CloseHandle(CE_HANDLE event)
{
    unsigned id = (unsigned)(uintptr_t)event;
    if (!stopped || !id || id > event_count || (closed_events & (1U << id)) ||
        (id == 1 && closed_events != 0x1cU))
        ++invalid;
    closed_events |= 1U << id;
    return 1;
}

int EventModify(CE_HANDLE event, uint32_t action)
{
    if ((uintptr_t)event != 1 || action != 3 || stopped)
        ++invalid;
    ++stopped;
    return 1;
}

void OutputDebugStringW(const CE_WCHAR *message) { (void)message; }

void Sleep(uint32_t ms)
{
    if (ms != 50 || !stopped)
        ++invalid;
    ++delays;
}

uint32_t WaitForSingleObject(CE_HANDLE handle, uint32_t ms)
{
    (void)handle; (void)ms;
    ++invalid;
    return WIN_WAIT_TIMEOUT;
}

uint32_t WaitForMultipleObjects(uint32_t count, const CE_HANDLE *events, int all, uint32_t timeout)
{
    if (count != 2 || (uintptr_t)events[0] != 3 || (uintptr_t)events[1] != 4 ||
        all || timeout != 35000 || stopped || close_attempts != all_keys)
        ++invalid;
    ++waits;
    return 0;
}

int32_t RegCreateKeyExW(CE_HANDLE root, const CE_WCHAR *path, uint32_t reserved, CE_WCHAR *cls,
                        uint32_t options, uint32_t access, void *security, CE_HANDLE *key,
                        uint32_t *disposition)
{
    unsigned index = index_of(path);
    unsigned mask = 1U << index;
    (void)reserved; (void)cls; (void)options; (void)access; (void)security;
    if (root != HKLM || stopped || opened != mask - 1 || close_attempts != opened)
        ++invalid;
    if (index == FAULT_KEY && fault == CREATE_FAIL)
        return WIN_ACCESS_DENIED;
    *key = (CE_HANDLE)(uintptr_t)(index + 1);
    *disposition = present & mask ? 2U : REG_CREATED_NEW_KEY;
    opened |= mask;
    created |= mask & ~present;
    present |= mask;
    return 0;
}

int32_t RegSetValueExW(CE_HANDLE key, const CE_WCHAR *name, uint32_t reserved, uint32_t type,
                       const void *value, uint32_t length)
{
    unsigned index = (unsigned)(uintptr_t)key - 1;
    (void)name; (void)reserved; (void)value;
    if (index >= KEY_COUNT) {
        ++invalid;
        return WIN_ACCESS_DENIED;
    }
    unsigned mask = 1U << index;
    if (!index || stopped || !(opened & mask) ||
        (close_attempts & mask) || (written & mask) || type != REG_SZ || length != sizeof(I30_AA_DRIVER_PATH))
        ++invalid;
    written |= mask;
    return index == FAULT_KEY && (fault == WRITE_FAIL || fault == WRITE_AND_DELETE_FAIL) ?
           WIN_ACCESS_DENIED : 0;
}

int32_t RegCloseKey(CE_HANDLE key)
{
    unsigned index = (unsigned)(uintptr_t)key - 1;
    if (index >= KEY_COUNT) {
        ++invalid;
        return WIN_ACCESS_DENIED;
    }
    unsigned mask = 1U << index;
    if (!(opened & mask) || (close_attempts & mask) || stopped)
        ++invalid;
    close_attempts |= mask;
    return index == FAULT_KEY && fault == CLOSE_FAIL ? WIN_ACCESS_DENIED : 0;
}

int32_t RegDeleteKeyW(CE_HANDLE root, const CE_WCHAR *path)
{
    unsigned index = index_of(path);
    unsigned mask = 1U << index;
    if (root != HKLM || !stopped || (created & mask) == 0 ||
        (present & mask) == 0 || (last_deleted && last_deleted <= mask))
        ++invalid;
    if (index == FAULT_KEY && fault == WRITE_AND_DELETE_FAIL) {
        ++delete_attempts;
        return WIN_ACCESS_DENIED;
    }
    present &= ~mask;
    deleted |= mask;
    last_deleted = mask;
    return 0;
}

static int listen_once(enum Fault step, unsigned inherited)
{
    fault = step;
    present = inherited;
    created = opened = written = close_attempts = deleted = last_deleted = delete_attempts = delays = 0;
    event_count = closed_events = stopped = waits = invalid = 0;
    const CE_WCHAR *outcome = i30_usb_listen(I30_USB_TEST, 0);
    unsigned expected_opened = step == NONE ? all_keys :
                               (1U << (step == CREATE_FAIL ? FAULT_KEY : FAULT_KEY + 1)) - 1;
    unsigned residual = step == WRITE_AND_DELETE_FAIL ? 1U << FAULT_KEY : 0;
    return !invalid && stopped == 1 && event_count == 4 && closed_events == 0x1eU &&
           waits == (step == NONE) && opened == expected_opened && close_attempts == opened &&
           written == (opened & ~1U) && created == (opened & ~inherited) &&
           present == (inherited | residual) && deleted == (created & ~residual) &&
           delete_attempts == (residual ? 4U : 0U) && delays == (residual ? 3U : 0U) &&
           outcome[0] == (step == NONE ? L'P' : residual ? L'U' : L'C');
}

int exercise(void)
{
    const unsigned inherited = (1U << 1) | (1U << 5);
    for (enum Fault step = CREATE_FAIL; step <= WRITE_AND_DELETE_FAIL; ++step) {
        if (!listen_once(step, inherited))
            return step;
        unsigned residual = present;
        if (!listen_once(NONE, residual))
            return step + 10;
    }
    return 0;
}
