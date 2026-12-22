/* Only the three established, empty preference markers. No device or recovery
 * writes. Do not interpret access errors as OFF or truncate a foreign file. */
#ifndef OASIS_HOME54_OPTIONS_H
#define OASIS_HOME54_OPTIONS_H
#include "../ce_startup_pref.h"
int DeleteFileW(const CE_WCHAR *);
int FlushFileBuffers(CE_HANDLE);
static const CE_WCHAR *const option_paths54[] = {
    W54(I30_USB_STARTUP_PREF), W54(I30_BOOT_AUTO_PREF), I30_AA_USB_AUDIO_PREF
};

static int read_option54(unsigned key)
{
    if (key >= 3) return -1;
    const CE_WCHAR *path=option_paths54[key];
    uint32_t attributes=GetFileAttributesW(path);
    if (attributes==UINT32_MAX) return GetLastError()==2 ? 0 : -1;
    if (attributes & 0x10) return -1;
    CE_HANDLE f=CreateFileW(path,0x80000000U,1,0,3,0x80,0);
    if (!f || f==(CE_HANDLE)-1) return -1;
    uint8_t byte;
    uint32_t n=1;
    int empty=ReadFile(f,&byte,1,&n,0) && !n;
    return CloseHandle(f) && empty ? 1 : -1;
}

static int toggle_option54(unsigned key,int shown)
{
    if ((shown!=0 && shown!=1) || key>=3 ||
        GetFileAttributesW(W54(I30_SAFE_MODE_PREF))!=UINT32_MAX || GetLastError()!=2 ||
        GetFileAttributesW(L"\\DiskA\\install.a")!=UINT32_MAX || GetLastError()!=2 ||
        read_option54(key)!=shown) return 0;
    const CE_WCHAR *path=option_paths54[key];
    if (shown) {
        if (!DeleteFileW(path)) return 0;
    } else {
        CE_HANDLE f=CreateFileW(path,0x40000000U,0,0,1,0x80,0); /* CREATE_NEW */
        if (!f || f==(CE_HANDLE)-1) return 0;
        int flushed=FlushFileBuffers(f);
        if (!CloseHandle(f)) return 0;
        if (!flushed) {
            /* Presence itself enables autostart. Only undo our own new
             * empty marker after a failed flush, never an existing value. */
            if (read_option54(key)==1) DeleteFileW(path);
            return 0;
        }
    }
    return read_option54(key)==!shown;
}
#endif
