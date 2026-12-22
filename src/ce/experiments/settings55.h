/* One manual operation on an explicitly prepared USB. Worker never calls
 * the UI, writes internal preferences or owns references to a window. */
#ifndef OASIS_SETTINGS55_H
#define OASIS_SETTINGS55_H
#include "preferences54.h"
typedef CE_HANDLE H;
typedef CE_WCHAR W;
typedef uint32_t U;
typedef uint64_t Q;
#include "../gates/store_layout.h"
extern int WriteFile(H,const void*,U,U*,void*);
extern void GlobalMemoryStatus(Memory*);

enum { USB55_BUSY=1, USB55_MEDIA, USB55_WRITE, USB55_READ, USB55_SAVED, USB55_PREVIEW };
typedef struct {
    H thread;
    U status, reading, detached, tick;
    Preferences54 data;
#ifdef OASIS_HOME58
    int shortcut;
#ifdef OASIS_HOME61
    U update61;
    int routing61;
    uint8_t system_origin, manager_origin, status61, sleep_preview;
#endif
#endif
} Settings55;
_Static_assert(sizeof(Settings55)<=64,"settings area");
extern Settings55 settings55;

static int eq55(const W *a,const W *b,U n) {
    for(U i=0;i<n;i++){
        U x=a[i],y=b[i];
        if(x>='A' && x<='Z') x+=32;
        if(y>='A' && y<='Z') y+=32;
        if(x!=y)return 0;
        if(!x)return 1;
    }
    return 0;
}
static int absent55(const W *path){
    return GetFileAttributesW(path)==UINT32_MAX && GetLastError()==2;
}
static int allowed55(void){
    return absent55(W54(I30_SAFE_MODE_PREF)) && absent55(L"\\DiskA\\install.a");
}
static int volume55(void){
    Volume usb,internal;
    Store s;
    usb.size=internal.size=sizeof(usb);
    s.size=sizeof(s);
    if(!CeGetVolumeInfoW(L"\\DiskB\\OASIS",0,&usb) ||
       !CeGetVolumeInfoW(L"\\DiskA\\",0,&internal) ||
       !usb.store[0] || !internal.store[0] || eq55(usb.store,internal.store,32) ||
       (usb.attr & 25) || (usb.flags & 80) || !(usb.flags&32))return 0;
    H it=FindFirstStore(&s);
    if(!it || it==(H)-1)return 0;
    U matches=0;
    for(U i=0;;i++){
        if(i>=16){matches=0;break;}
        if(eq55(usb.store,s.dev,8) || eq55(usb.store,s.name,32)){
            if(!((s.type|s.sdi_type)&1024) || eq55(s.dev,L"DSK1:",8) ||
               eq55(internal.store,s.dev,8) || eq55(internal.store,s.name,32)){
                matches=0;break;
            }
            matches++;
        }
        s.size=sizeof(s);
        if(!FindNextStore(it,&s)){
            if(GetLastError()!=259 && GetLastError()!=18)matches=0;
            break;
        }
    }
    if(!FindCloseStore(it) || matches!=1)return 0;
    U attr=GetFileAttributesW(L"\\DiskB\\OASIS");
    if(attr==UINT32_MAX || !(attr&16))return 0;
    static const W *const excluded[]={
        L"\\DiskB\\GD13MY",L"\\DiskB\\install.ini",L"\\DiskB\\install.a",
        L"\\DiskB\\install.crc",L"\\DiskB\\i30_2013.ver",L"\\DiskB\\OASIS43",
        L"\\DiskB\\Temp",L"\\DiskB\\AutoRun.exe"};
    for(U i=0;i<sizeof(excluded)/sizeof(*excluded);++i)if(!absent55(excluded[i]))return 0;
    return allowed55();
}

static U worker55(void *arg){
    Settings55 *s=arg;
    static const W file[]=L"\\DiskB\\OASIS\\settings.bin";
    uint8_t saved[PREF54_BYTES],raw[PREF54_BYTES+1];
    U count=0;
    if(!volume55())return USB55_MEDIA;
    if(!s->reading){
        if(!export54(&s->data,saved,sizeof(saved)))return USB55_WRITE;
        H h=CreateFileW(file,0x40000000U,0,0,1,0x80,0); /* CREATE_NEW */
        if(!h || h==(H)-1)return USB55_WRITE;
        int ok=WriteFile(h,saved,sizeof(saved),&count,0) && count==sizeof(saved) && FlushFileBuffers(h);
        if(!CloseHandle(h) || !ok || !volume55())return USB55_WRITE;
    }
    H h=CreateFileW(file,0x80000000U,0,0,3,0x80,0);
    if(!h || h==(H)-1)return USB55_READ;
    count=0;
    int ok=ReadFile(h,raw,sizeof(raw),&count,0);
    if(!CloseHandle(h) || !ok || count!=PREF54_BYTES)return USB55_READ;
    if(!s->reading){
        for(U i=0;i<count;i++)if(saved[i]!=raw[i])return USB55_WRITE;
        return USB55_SAVED;
    }
    if(!preview54(raw,count,&s->data) || s->data.reverse_mode || s->data.attenuation || s->data.privacy)
        return USB55_READ;
    return USB55_PREVIEW;
}
#endif
