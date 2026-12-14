/* RAM-only automatic USB handoff. No WinCE registry, audio device or phone. */
#include "../src/ce/ce_aa_usb_session.c"

enum {
    NORMAL, DISABLED, SAFE, SAFE_AFTER_SETUP, SAFE_AFTER_REGISTER, SAFE_AT_TIMEOUT,
    DISABLED_DURING_CLEANUP, SAFE_DURING_CLEANUP, STOP_ERROR, CLOSE_ERROR, CLOSE_SWITCH, CLOSE_READY, CLOSE_FAILURE, DENIED, PATH_LOST, DIRECTORY, N_CASES
};
static unsigned scenario, safe, disabled, opened, closed, waited, created, removed, stops, wrong;
static const CE_WCHAR safe_path[] = WIDE_STRING(I30_SAFE_MODE_PREF);

static int same(const CE_WCHAR *left, const CE_WCHAR *right)
{
    while (*left && *left == *right) { ++left; ++right; }
    return *left == *right;
}
uint32_t GetFileAttributesW(const CE_WCHAR *path)
{
    if (same(path, autostart)) return disabled ? UINT32_MAX : 0x80;
    if (same(path, safe_path)) return scenario == DIRECTORY ? 0x10 : (safe ? 0x80 : UINT32_MAX);
    wrong = 1;
    return UINT32_MAX;
}
CE_HANDLE CreateEventW(void *sa, int manual, int initial, const CE_WCHAR *name)
{
    if (sa || !manual || initial || !name) wrong = 1;
    ++opened;
    if (scenario == SAFE_AFTER_SETUP && opened == 4) safe = 1;
    return (CE_HANDLE)opened;
}
uint32_t GetLastError(void)
{
    return scenario == DENIED ? WIN_ACCESS_DENIED :
           (scenario == PATH_LOST ? WIN_PATH_NOT_FOUND : WIN_FILE_NOT_FOUND);
}
int CloseHandle(CE_HANDLE h)
{
    if (!stops || !h || (unsigned)h > opened || (closed & (1U << (unsigned)h))) wrong = 1;
    closed |= 1U << (unsigned)h;
    return !(scenario >= CLOSE_ERROR && (unsigned)h == scenario - CLOSE_ERROR + 1);
}
void Sleep(uint32_t ms) { wrong = 1; }
void OutputDebugStringW(const CE_WCHAR *message) {}
int EventModify(CE_HANDLE h, uint32_t action)
{
    if (h == (CE_HANDLE)3 && action == 2U) return 1;
    if (h != (CE_HANDLE)1 || action != 3U || stops) wrong = 1;
    ++stops;
    return scenario != STOP_ERROR;
}
uint32_t WaitForSingleObject(CE_HANDLE h, uint32_t ms)
{
    wrong = 1;
    return WIN_WAIT_TIMEOUT;
}
uint32_t WaitForMultipleObjects(uint32_t n, const CE_HANDLE *h, int all, uint32_t ms)
{
    if (n != 2 || h[0] != (CE_HANDLE)3 || h[1] != (CE_HANDLE)4 || all || ms != 1000) wrong = 1;
    ++waited;
    if (scenario == SAFE_AT_TIMEOUT && waited == 1) {
        safe = 1;
        return WIN_WAIT_TIMEOUT;
    }
    return 0;
}
int32_t RegCreateKeyExW(CE_HANDLE parent, const CE_WCHAR *path, uint32_t reserved,
                        CE_WCHAR *cls, uint32_t opts, uint32_t access, void *security,
                        CE_HANDLE *key, uint32_t *disposition)
{
    if (parent != HKLM || stops || created >= 6 || path != client_keys[created]) wrong = 1;
    *key = (CE_HANDLE)(++created);
    *disposition = REG_CREATED_NEW_KEY;
    return 0;
}
int32_t RegSetValueExW(CE_HANDLE key, const CE_WCHAR *name, uint32_t r,
                       uint32_t type, const void *value, uint32_t length)
{
    if (stops || type != REG_SZ || length != sizeof(I30_AA_DRIVER_PATH)) wrong = 1;
    if (scenario == SAFE_AFTER_REGISTER && created == 6) safe = 1;
    return 0;
}
int32_t RegCloseKey(CE_HANDLE key) { return 0; }
int32_t RegDeleteKeyW(CE_HANDLE parent, const CE_WCHAR *path)
{
    if (parent != HKLM || !stops || removed >= created ||
        client_keys[created-removed-1] != path) wrong = 1;
    ++removed;
    if (scenario == DISABLED_DURING_CLEANUP) disabled = 1;
    if (scenario == SAFE_DURING_CLEANUP) safe = 1;
    return 0;
}
int exercise(void)
{
    unsigned failures = 0;
    for (scenario = NORMAL; scenario < N_CASES; ++scenario) {
        opened = closed = waited = created = removed = stops = wrong = 0;
        safe = scenario == SAFE;
        disabled = scenario == DISABLED;
        const CE_WCHAR *message = i30_usb_listen(I30_USB_AUTOSTART, 0);
        unsigned active = scenario != DISABLED && scenario != SAFE && scenario < DENIED;
        unsigned registered = active && scenario != SAFE_AFTER_SETUP;
        unsigned wait = registered && scenario != SAFE_AFTER_REGISTER;
        if (!message || (message[0] == L'P') != (scenario == NORMAL) || wrong ||
            opened != 4 * active || stops != active || closed != (2U << opened) - 2 ||
            created != 6 * registered || removed != created || waited != wait)
            failures |= 1U << scenario;
    }
    return failures;
}
