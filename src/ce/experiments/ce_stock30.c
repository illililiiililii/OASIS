/* OASIS .061 first-install input gate. No install, write or reset imports.
 * Result 10 only attests to the sampled inputs. Never grants write authority. */
#include "ce_minimal.h"
#include <bearssl_hash.h>
#include <stdint.h>
#include <string.h>
typedef struct { const CE_WCHAR *path; uint32_t bytes; unsigned char sha[32]; } Member;
#include "stock30.h"

extern int GetDiskFreeSpaceExW(const CE_WCHAR *, uint64_t *, uint64_t *, uint64_t *);
extern uint32_t GetFileSize(CE_HANDLE, uint32_t *);
extern uint32_t GetFileAttributesW(const CE_WCHAR *);
#define MEMBERS (sizeof(stock)/sizeof(stock[0]))
#define INVALID ((CE_HANDLE)-1)
typedef struct { uint64_t total, available, free; } Space;
typedef struct {
    CE_HANDLE handles[MEMBERS];
    unsigned char buf[65536];
    Space initial[2];
} State;

static int volume(Space *before, const CE_WCHAR *path, uint32_t min, uint32_t max, int final)
{
    Space now = {0};
    if (!GetDiskFreeSpaceExW(path,&now.available,&now.total,&now.free) ||
        now.free > now.total || now.available > now.free || now.available < min ||
        now.total > max) return 0;
    if (!final) { *before = now; return 1; }
    return now.total == before->total && now.available >= before->available && now.free >= before->free;
}

static int valid(State *s, int final)
{
    static const CE_WCHAR *const markers[] = {
        L"\\DiskA\\install.a", L"\\DiskA\\i30boot.opt", L"\\DiskA\\i30auto.opt",
        L"\\DiskA\\i30-aa-usb-pending.opt", L"\\DiskA\\i30-aa-safe.opt",
        L"\\DiskA\\Application\\NAVI\\i30usb.dll", L"\\DiskA3\\i30-aa-neon-bgra.opt"
    };
    for (unsigned i=0;i<sizeof(markers)/sizeof(markers[0]);++i) {
        if (GetFileAttributesW(markers[i]) != 0xffffffffU) return 0;
        uint32_t code=GetLastError();
        if (code!=2 && code!=3) return 0;
    }
    return volume(&s->initial[0],L"\\DiskA\\",MIN_DISKA,524288U*512U,final) &&
           volume(&s->initial[1],L"\\DiskA3\\",8U<<20,131072U*512U,final);
}

static int sized(CE_HANDLE h, const Member *m)
{
    uint32_t hi = 0;
    return GetFileSize(h,&hi)==m->bytes && !hi;
}

static int validate(State *s)
{
    if (!valid(s,0)) return 2;
    for (unsigned i=0;i<MEMBERS;++i) {
        CE_HANDLE h=CreateFileW(stock[i].path,0x80000000U,1,0,3,0,0);
        if (!h || h==INVALID) return 3;
        s->handles[i]=h;
        if (!sized(h,&stock[i])) return 4;
    }
    for (unsigned i=0;i<MEMBERS;++i) {
        br_sha256_context ctx;
        unsigned char out[32];
        br_sha256_init(&ctx);
        for (uint32_t left=stock[i].bytes;left;) {
            uint32_t n=left>sizeof(s->buf)?sizeof(s->buf):left, got=0;
            if (!ReadFile(s->handles[i],s->buf,n,&got,0) || got!=n) return 5;
            br_sha256_update(&ctx,s->buf,n);
            left-=n;
        }
        br_sha256_out(&ctx,out);
        if (memcmp(out,stock[i].sha,32)) return 6;
    }
    for (unsigned i=0;i<MEMBERS;++i)
        if (!sized(s->handles[i],&stock[i])) return 7;
    return valid(s,1)?10:8;
}

void i30_ce_entry(void)
{
    CE_HANDLE heap=GetProcessHeap();
    State *s=HeapAlloc(heap,8,sizeof(State));
    int result=1;
    if (s) {
        result=validate(s);
        for (unsigned i=0;i<MEMBERS;++i)
            if (s->handles[i] && !CloseHandle(s->handles[i])) result=9;
        if (!HeapFree(heap,0,s)) result=9;
    }
    OutputDebugStringW(result==10?L"OASIS stock content and space sampled, HOLD\r\n":
                                  L"OASIS stock or space unavailable, HOLD\r\n");
    ExitThread(result);
}
