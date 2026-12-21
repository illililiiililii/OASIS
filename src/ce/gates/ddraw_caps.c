/* CE6 ddraw.h ABI. Query only. A DirectDraw object can initialize hardware.
 * No cooperative level change, surface, overlay, lock or display switch. */
#include "gate.h"
extern H LoadLibraryW(const W*);
extern int FreeLibrary(H);
extern void *GetProcAddressW(H,const W*);

typedef struct Draw Draw;
typedef struct {
    void *unknown[2];
    U (*release)(Draw*);
    void *unused[6];
    U (*caps)(Draw*,U*,U*);
    U (*mode)(Draw*,U*);
    U (*codes)(Draw*,U*,U*);
} Methods;
struct Draw {const Methods *api;};
_Static_assert(offsetof(Methods,caps)==36 && offsetof(Methods,codes)==44,"CE6 DD slots");

static int query(Draw *d){
    U caps[32]={sizeof(caps)},mode[27]={sizeof(mode)},list[64]={0},count=64;
    sync_log("BEFORE_CAPS");
    U hr=d->api->caps(d,caps,0);
    str("DDCAPS hr=");hex32(hr);
    if(!hr){
        key("total",caps[1]);key("free",caps[2]);key("surface",caps[4]);key("fourcc",caps[5]);
        key("blt",caps[7]);key("colorkey",caps[8]);key("alpha",caps[9]);
        key("overlay",caps[18]);key("max",caps[19]);key("visible",caps[20]);
        key("src_align",caps[21]);key("dst_align",caps[23]);
    }
    end();
    if(hr)return 1;
    sync_log("BEFORE_DISPLAY_MODE");
    hr=d->api->mode(d,mode);
    str("DISPLAY_MODE hr=");hex32(hr);
    if(!hr){
        key("flags",mode[1]);key("w",mode[3]);key("h",mode[2]);key("pitch_raw",mode[4]);
        key("pf_flags",mode[18]);key("fourcc",mode[19]);key("bits",mode[20]);
        for(U i=21;i<25;i++){str(" ");hex32(mode[i]);}
    }
    end();
    if(hr || caps[5]>64)return 1;
    if(!caps[5])return 0;
    sync_log("BEFORE_FOURCC");
    hr=d->api->codes(d,&count,list);
    str("FOURCC hr=");hex32(hr);key("count",count);
    if(!hr && count<=64)
        for(U i=0;i<count;i++){str(" ");hex32(list[i]);}
    end();
    return hr || count!=caps[5];
}

int inspect_gate(void){
    sync_log("BEFORE_DDRAW_LOAD");
    H lib=LoadLibraryW(L"\\Windows\\ddraw.dll");
    if(!lib)fail("no_ddraw");
    U (*create)(void*,Draw**,void*)=GetProcAddressW(lib,L"DirectDrawCreate");
    int partial=1;
    if(create){
        Draw *d=0;
        sync_log("BEFORE_DDRAW_CREATE");
        U hr=create(0,&d,0);
        str("CREATE hr=");hex32(hr);end();
        if(!hr && d){
            partial=query(d);
            sync_log("BEFORE_RELEASE");
            key("refs",d->api->release(d));end();
        }
    }
    sync_log("BEFORE_UNLOAD");
    return !FreeLibrary(lib) || partial;
}
