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

enum { USB55_BUSY=1, USB55_MEDIA, USB55_WRITE, USB55_READ, USB55_SAVED,
#ifdef OASIS_BACKUP75
       USB75_SAME, USB75_EXISTS,
#endif
       USB55_PREVIEW };
typedef struct {
    H thread;
    U status, reading, detached, tick;
    Preferences54 data;
#ifdef OASIS_HOME58
#ifdef OASIS_STATUS92
    /* read58 returns -1 or a bounded footer index. Keep the 64-byte ABI. */
#ifdef OASIS_LAB94
    int8_t shortcut, lab94;
#else
    int16_t shortcut;
#endif
    uint16_t free92;
#else
    int shortcut;
#endif
#ifdef OASIS_HOME61
    U update61;
#ifdef OASIS_SETTINGS63
    U minute63;
#ifdef OASIS_CHIME66
    U tap_tick;
    volatile int32_t playing66;
    uint8_t taps, tones, invalid66;
#ifdef OASIS_ROUTE96_VIEW
    uint8_t path96; /* ABI padding after invalid66 */
#endif
#endif
#endif
    int routing61;
#ifdef OASIS_LAB94
    uint8_t system_origin, manager_origin, status61, sleep_preview:1, from94:1;
#else
    uint8_t system_origin, manager_origin, status61, sleep_preview;
#endif
#ifdef OASIS_MEDIA77
    const W *lease77;
#endif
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

#ifdef OASIS_HOME61
/* Old backups have all three fields clear. Never infer a preference from them. */
static int unpack61(const Preferences54 *p){
    U a=p->attenuation;
    if(!a && !p->reverse_mode && !p->privacy)return -1;
    if(!valid54(p) || a<20 || a>80 || a%20)return -2;
    return (int)(p->reverse_mode|((a/20-1)<<2)|(p->privacy<<4));
}
static void pack61(Preferences54 *p,U v){
    p->reverse_mode=v&3;
    p->attenuation=20*(((v>>2)&3)+1);
    p->privacy=(v>>4)&1;
}
#endif
static U worker55(void *arg){
    Settings55 *s=arg;
    static const W file[]=L"\\DiskB\\OASIS\\settings.bin";
    uint8_t saved[PREF54_BYTES],raw[PREF54_BYTES+1];
    U count=0;
    if(!volume55())return USB55_MEDIA;
#ifdef OASIS_BACKUP75
    int existing=0;
#endif
    if(!s->reading){
        if(!export54(&s->data,saved,sizeof(saved)))return USB55_WRITE;
        H h=CreateFileW(file,0x40000000U,0,0,1,0x80,0); /* CREATE_NEW */
#ifdef OASIS_BACKUP75
        if(!h || h==(H)-1){
            if(GetLastError()!=80)return USB55_WRITE; /* CREATE_NEW: ERROR_FILE_EXISTS */
            existing=1;
        }else
#else
        if(!h || h==(H)-1)return USB55_WRITE;
#endif
        {
        int ok=WriteFile(h,saved,sizeof(saved),&count,0) && count==sizeof(saved) && FlushFileBuffers(h);
        if(!CloseHandle(h) || !ok || !volume55())return USB55_WRITE;
        }
    }
    H h=CreateFileW(file,0x80000000U,0,0,3,0x80,0);
    if(!h || h==(H)-1)return USB55_READ;
    count=0;
    int ok=ReadFile(h,raw,sizeof(raw),&count,0);
#ifdef OASIS_BACKUP75
    if(!CloseHandle(h) || !ok)return s->reading ? USB55_READ : USB55_WRITE;
    if(!volume55())return USB55_MEDIA;
    if(existing){
        if(count!=sizeof(saved))return USB75_EXISTS;
        for(U i=0;i<count;i++)if(saved[i]!=raw[i])return USB75_EXISTS;
        return USB75_SAME;
    }
#else
    if(!CloseHandle(h) || !ok)return USB55_READ;
#endif
    if(count!=PREF54_BYTES)return USB55_READ;
    if(!s->reading){
        for(U i=0;i<count;i++)if(saved[i]!=raw[i])return USB55_WRITE;
        return USB55_SAVED;
    }
    if(!preview54(raw,count,&s->data))return USB55_READ;
#ifdef OASIS_HOME61
    if(unpack61(&s->data)<-1)return USB55_READ;
#else
    if(s->data.reverse_mode || s->data.attenuation || s->data.privacy)return USB55_READ;
#endif
    return USB55_PREVIEW;
}
#endif
