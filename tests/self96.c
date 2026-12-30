/* Internal x64 sampling profiler for one offline test thread only.
 * No target ID, memory reads, stack traces or system-wide providers.
 * All samples stay in-process. Only relative symbol counts are reported. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdint.h>

#ifndef _M_X64
#error Requires x64 Windows
#endif

typedef struct {
    uint64_t pc, cycles, tick, overhead;
    DWORD type, protection;
    uint64_t region;
} Sample;

static struct {
    HANDLE owner, thread, stop, timer;
    volatile LONG started;
    DWORD count;
    Sample samples[160000];
} s;

static DWORD WINAPI collect(void *unused)
{
    (void)unused;
    LARGE_INTEGER next, first, last;
    HANDLE waits[2]={s.stop,s.timer};
    DWORD seed=1234567;
    CONTEXT ctx={0};
    while (s.count<ARRAYSIZE(s.samples)) {
        seed=1664525u*seed+1013904223u;
        next.QuadPart=-(30000+(LONGLONG)(seed%50000));
        if (!SetWaitableTimer(s.timer,&next,0,NULL,NULL,FALSE)) return 1;
        DWORD reason=WaitForMultipleObjects(2,waits,FALSE,5000);
        if (reason==WAIT_OBJECT_0) return 0;
        if (reason!=WAIT_OBJECT_0+1) return 2;
        ULONGLONG cycles;
        if (!QueryThreadCycleTime(s.owner,&cycles)) return 3;
        QueryPerformanceCounter(&first);
        ctx.ContextFlags=CONTEXT_CONTROL;
        /* The test owns the calling thread. No DLL loading, allocation,
         * locks, I/O or Python while capturing its instruction pointer. */
        DWORD level=SuspendThread(s.owner);
        if (level==(DWORD)-1) return 4;
        BOOL valid=GetThreadContext(s.owner,&ctx);
        DWORD restored=ResumeThread(s.owner);
        if (restored!=1 || level!=0 || !valid) return 5;
        QueryPerformanceCounter(&last);
        MEMORY_BASIC_INFORMATION info;
        if (!VirtualQuery((const void *)(uintptr_t)ctx.Rip,&info,sizeof info)) return 6;
        Sample *row=&s.samples[s.count++];
        row->pc=ctx.Rip;
        row->cycles=cycles;
        row->tick=last.QuadPart;
        row->overhead=last.QuadPart-first.QuadPart;
        row->type=info.Type;
        row->protection=info.Protect;
        row->region=info.RegionSize;
    }
    return 7;
}

static void release(void)
{
    if (s.thread) CloseHandle(s.thread);
    if (s.owner) CloseHandle(s.owner);
    if (s.timer) CloseHandle(s.timer);
    if (s.stop) CloseHandle(s.stop);
    s.thread=s.owner=s.timer=s.stop=NULL;
}

__declspec(dllexport) int start96(void)
{
    /* One measurement per fresh interpreter. No handles to other processes. */
    if (InterlockedCompareExchange(&s.started,1,0)) return 0;
    HANDLE here=GetCurrentProcess();
    if (!DuplicateHandle(here,GetCurrentThread(),here,&s.owner,
        THREAD_SUSPEND_RESUME|THREAD_GET_CONTEXT|THREAD_QUERY_INFORMATION,FALSE,0)) return 0;
    s.stop=CreateEventW(NULL,TRUE,FALSE,NULL);
    s.timer=CreateWaitableTimerExW(NULL,NULL,CREATE_WAITABLE_TIMER_HIGH_RESOLUTION,
                                  TIMER_MODIFY_STATE|SYNCHRONIZE);
    if (s.stop && s.timer) s.thread=CreateThread(NULL,0,collect,NULL,0,NULL);
    if (s.thread) return 1;
    release();
    return 0;
}

__declspec(dllexport) DWORD finish96(const Sample **rows)
{
    DWORD status;
    if (!s.thread || GetThreadId(s.owner)!=GetCurrentThreadId()) return 0;
    SetEvent(s.stop);
    WaitForSingleObject(s.thread,INFINITE);
    BOOL complete=GetExitCodeThread(s.thread,&status);
    release();
    if (!complete || status!=0) return 0;
    *rows=s.samples;
    return s.count;
}
