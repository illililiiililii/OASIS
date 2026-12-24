/* Execute the actual settings USB worker against a bounded CE store in ARM. */
#include "../src/ce/ce_minimal.h"
#define W54_(s) L##s
#define W54(s) W54_(s)
uint32_t GetFileAttributesW(const CE_WCHAR *);
#include "../src/ce/experiments/home54_options.h"
#include "../src/ce/experiments/settings55.h"

static U failure,len,opened,closed,error,store_opens,store_closes,writes;
static uint8_t disk[25];
U GetLastError(void){return error;}
int CeGetVolumeInfoW(const W *path,U flags,Volume *v){
    *v=(Volume){.size=sizeof(*v),.flags=32,.store={'D','S','K','1',':',0}};
    if(path[5]=='B' && failure!=1)v->store[3]='2';
    return failure!=2;
}
H FindFirstStore(Store *s){
    ++store_opens;
    *s=(Store){.size=sizeof(*s),.type=failure==3 ? 0:1024,.dev={'D','S','K','2',':',0}};
    return (H)3;
}
int FindNextStore(H h,Store *s){error=failure==4 ? 5:259;return 0;}
int FindCloseStore(H h){++store_closes;return 1;}
U GetFileAttributesW(const W *path){
    error=2;
    if(eq55(path,L"\\DiskB\\OASIS",32))return 16;
    if((failure==5 && eq55(path,L"\\DiskB\\OASIS43",32)) ||
       (failure==6 && eq55(path,L"\\DiskB\\GD13MY",32)) ||
       (failure==7 && eq55(path,L"\\DiskA\\install.a",32)))return 16;
    return UINT32_MAX;
}
H CreateFileW(const W *path,U access,U share,void *sec,U creation,U attrs,H temp){
    if(!eq55(path,L"\\DiskB\\OASIS\\settings.bin",40) || share)return (H)-1;
    if(access==0x40000000U && creation==1 && !len){++opened;return (H)1;}
    if(access==0x80000000U && creation==3 && len){++opened;return (H)2;}
    error=access==0x40000000U && creation==1 && len ? 80:5;
    return (H)-1;
}
int CloseHandle(H h){++closed;return 1;}
int FlushFileBuffers(H h){return failure!=8;}
int WriteFile(H h,const void *b,U n,U *out,void *ov){
    if(h!=(H)1 || n!=24)return 0;
    ++writes;
    *out=len=n-(failure==9);
    for(U i=0;i<len;i++)disk[i]=((const uint8_t*)b)[i];
    return 1;
}
int ReadFile(H h,void *b,U n,U *out,void *ov){
    if(h!=(H)2 || n!=25)return 0;
    *out=len;
    for(U i=0;i<len;i++)((uint8_t*)b)[i]=disk[i];
    if(failure==10)((uint8_t*)b)[12]^=1;
    if(failure==11)failure=7; /* install.a appears before post-read verification */
    return 1;
}
int exercise(void){
    Settings55 s={.data={1,0,1,1,0,0,0}};
    for(failure=1;failure<=7;failure++)
        if(worker55(&s)!=USB55_MEDIA || writes)return 1;
    for(failure=8;failure<=10;failure++){
        len=0;
        if(worker55(&s)!=USB55_WRITE)return 2;
    }
    failure=len=0;
    if(worker55(&s)!=USB55_SAVED || writes!=4 || len!=24)return 3;
#ifdef OASIS_BACKUP75
    if(worker55(&s)!=USB75_SAME || writes!=4)return 4;
    s.data.on_boot=0;
    if(worker55(&s)!=USB75_EXISTS || writes!=4)return 41;
    for(len=23;len<=25;len+=2)if(worker55(&s)!=USB75_EXISTS || writes!=4)return 42;
    len=24;
    failure=11;
    if(worker55(&s)!=USB55_MEDIA || writes!=4)return 43;
    failure=0;
#else
    if(worker55(&s)!=USB55_WRITE || writes!=4)return 4;
#endif
    s.reading=1;
    s.data.on_boot=0;
    if(worker55(&s)!=USB55_PREVIEW || s.data.on_boot!=1)return 5;
    for(len=23;len<=25;len+=2)if(worker55(&s)!=USB55_READ)return 6;
    len=24;
    disk[10]^=1;
    if(worker55(&s)!=USB55_READ)return 7;
    s.data.privacy=1;
    if(!export54(&s.data,disk,24) || worker55(&s)!=USB55_READ)return 8;
    return opened!=closed || store_opens!=store_closes || writes!=4 ? 9:0;
}
