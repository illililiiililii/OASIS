/* .061 ARM user programs. Only an existing, unused ticket on a USB store is writable. */
#ifndef OASIS_GATE_H
#define OASIS_GATE_H
#include "ce_minimal.h"
#include <stddef.h>
#include <string.h>
typedef CE_HANDLE H;
typedef CE_WCHAR W;
typedef unsigned U;
typedef uint64_t Q;
#define BAD ((H)-1)
#define ROOT WSTR("\\DiskB\\OASIS43\\")
#ifdef SW46_UTF16
#define WIDE(x) u##x
#else
#define WIDE(x) L##x
#endif
#define WSTR(x) WIDE(x)
typedef struct { U size,attr,flags,block; W store[32],part[32]; } Volume;
typedef struct {
    U size; W dev[8],name[32]; U cls,type,sdi_size; W profile[32];
    U sdi_class,sdi_type,sdi_flags,flags; Q sectors; U sector_bytes;
    Q unallocated,biggest; U dates[4],attributes,parts,mounts;
} Store;
typedef struct { U length,load,ram,free,page,free_page,virt,free_virt; } Memory;
_Static_assert(sizeof(Volume)==144 && sizeof(Store)==240 && offsetof(Store,sector_bytes)==184,"CE6 StoreMgr ABI");
extern int CeGetVolumeInfoW(const W*,U,Volume*);
extern H FindFirstStore(Store*);
extern int FindNextStore(H,Store*);
extern int FindCloseStore(H);
extern U GetFileAttributesW(const W*);
extern U GetFileSize(H,U*);
extern int WriteFile(H,const void*,U,uint32_t*,void*);
extern int FlushFileBuffers(H);
extern U SetFilePointer(H,int,int*,U);
extern void GlobalMemoryStatus(Memory*);
extern void Sleep(U);
extern void *LocalAlloc(U,U);
extern H LocalFree(H);
extern int IsProcessorFeaturePresent(U);
int inspect_gate(void);
void str(const char*);
void wide(const W*,U);
void num(Q);
void hex32(U);
void key(const char*,Q);
void end(void);
void sync_log(const char*);
void fail(const char*) __attribute__((noreturn));
int eq(const W*,const W*,U);
static inline Memory memory(void) {
    Memory m={sizeof(m)};
    GlobalMemoryStatus(&m);
    return m;
}
#endif
