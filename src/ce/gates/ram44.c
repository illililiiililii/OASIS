/* PC Explorer fixture only. Never packaged as a diagnostic. No staging writes. */
#include "gate.h"
extern int GetStoreInformation(U*);
extern int GetSystemMemoryDivision(U*,U*,U*);
extern int GetDiskFreeSpaceExW(const W*,Q*,Q*,Q*);

int inspect_gate(void){
    U store[2]={0},a=0,b=0,page=0;
    Memory m=memory();
    str("MEM");key("ram",m.ram);key("free",m.free);key("free_va",m.free_virt);end();
    if(GetStoreInformation(store)){
        str("STORE");key("bytes",store[0]);key("free",store[1]);end();
    }else str("STORE unknown\r\n");
    if(GetSystemMemoryDivision(&a,&b,&page)){
        str("DIV");key("store",a);key("ram",b);key("page",page);end();
    }else str("DIV unknown\r\n");
    const W *paths[]={L"\\",L"\\Temp",L"\\Windows",L"\\Documents and Settings",L"\\DiskA3\\"};
    for(U i=0;i<5;i++){
        Volume v={sizeof(v)};
        Q available=0,total=0,freebytes=0;
        str("PATH ");wide(paths[i],40);key("attr",GetFileAttributesW(paths[i]));
        if(CeGetVolumeInfoW(paths[i],0,&v)){
            str(" store=");wide(v.store,32);str(" part=");wide(v.part,32);
            key("flags",v.flags);key("volume_attr",v.attr);
        }
        if(GetDiskFreeSpaceExW(paths[i],&available,&total,&freebytes)){
            key("available",available);key("total",total);key("free",freebytes);
        }
        end();
    }
    return 0;
}
