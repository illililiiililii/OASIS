/* Diagnostic-only CE thread probe. Never enables CP10/11 or FPEXC.
 * Build as an isolated executable, never bundle with firmware or run on a
 * device unless the feature gate and an approved test environment allow it. */
#include <stdint.h>

typedef void *HANDLE;
typedef uint32_t DWORD;
typedef int32_t LONG;
typedef unsigned short WCHAR;
extern int IsProcessorFeaturePresent(DWORD);
extern HANDLE CreateEventW(void *, int, int, const WCHAR *);
extern HANDLE CreateThread(void *, DWORD, DWORD (*)(void *), void *, DWORD, DWORD *);
extern DWORD WaitForSingleObject(HANDLE, DWORD);
extern int SetEvent(HANDLE);
extern int CloseHandle(HANDLE);
extern void Sleep(DWORD);
extern LONG InterlockedIncrement(volatile LONG *);
extern void i30_neon_pattern(const uint64_t *, uint64_t *, uint32_t);

enum { PF_ARM_NEON = 0x8000001bU, WAIT_OBJECT_0 = 0, WAIT_TIMEOUT = 258,
       ITERATIONS = 64, SPINS = 1000000 };
typedef struct {
    HANDLE start;
    volatile LONG *ready;
    uint64_t input[32], output[32];
    uint32_t failures, completed;
} Context;

static DWORD worker(void *argument)
{
    Context *c = argument;
    InterlockedIncrement(c->ready);
    if (WaitForSingleObject(c->start, 10000) != WAIT_OBJECT_0)
        return 2;
    for (unsigned n = 0; n < ITERATIONS; ++n) {
        /* No OS call between pattern load and capture: only asynchronous
         * scheduling can interrupt this assembly interval. */
        i30_neon_pattern(c->input, c->output, SPINS);
        for (unsigned i = 0; i < 32; ++i)
            if (c->output[i] != c->input[i])
                ++c->failures;
        ++c->completed;
        Sleep(0);
    }
    return 0;
}

/* Return 10 on unavailable feature, 11 setup failure, 12 timeout and 13 on
 * corruption. Exit 0 means patterns survived this run, not that scheduling
 * was observed or that real hardware is proven safe. */
int neon_preemption_probe(void)
{
    if (!IsProcessorFeaturePresent(PF_ARM_NEON))
        return 10;
    HANDLE start = CreateEventW(0, 1, 0, 0), threads[2] = {0, 0};
    if (!start)
        return 11;
    volatile LONG ready = 0;
    Context c[2] = {{0}, {0}};
    int result = 0;
    for (unsigned t = 0; t < 2; ++t) {
        c[t].start = start;
        c[t].ready = &ready;
        for (unsigned i = 0; i < 32; ++i)
            c[t].input[i] = ((uint64_t)(0x12340000U + t*0x33330000U + i) << 32) | (0xabcd0000U + i);
        threads[t] = CreateThread(0, 0, worker, &c[t], 0, 0);
        if (!threads[t]) { result = 11; break; }
    }
    if (!result) {
        for (unsigned n = 0; n < 10000 && ready != 2; ++n) Sleep(1);
        if (ready != 2) result = 12;
    }
    SetEvent(start);
    /* Stack-owned contexts cannot be returned while a worker is alive. A
     * stuck driver or kernel can therefore block this diagnostic indefinitely. */
    for (unsigned t = 0; t < 2; ++t) {
        if (threads[t]) {
            if (WaitForSingleObject(threads[t], 0xffffffffU) != WAIT_OBJECT_0) result = 12;
            CloseHandle(threads[t]);
        }
    }
    if (!result && (c[0].failures || c[1].failures ||
                    c[0].completed != ITERATIONS || c[1].completed != ITERATIONS)) result = 13;
    CloseHandle(start);
    return result;
}

/* Link only with a compatible CE SDK/CRT in a diagnostic output directory. */
int WinMain(void *instance, void *previous, WCHAR *command, int show)
{
    (void)instance; (void)previous; (void)command; (void)show;
    return neon_preemption_probe();
}
