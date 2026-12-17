"""Exercise the actual CE enumeration and free-space functions on ARM."""
from pathlib import Path
from unicorn.arm_const import UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0
from oasis_pages26_arm import compile_probe

STUB = r"""
typedef unsigned DWORD;
typedef unsigned HANDLE;
typedef struct {unsigned long long QuadPart;} ULARGE_INTEGER;
struct STOREINFO {DWORD cbSize;const wchar_t*szDeviceName;DWORD dwBytesPerSector,dwPartitionCount;};
struct PARTINFO {DWORD cbSize;const wchar_t *szVolumeName,*szFileSys,*szPartitionName;
                 unsigned long long snNumSectors;DWORD bPartType,dwAttributes;};
#define INVALID_HANDLE_VALUE (~0u)
#define ERROR_NO_MORE_ITEMS 259
#define wsprintfW(...) (void)message
#define OutputDebugStringW(...) (void)message
extern "C" void *memset(void *p,int v,unsigned n){
    unsigned char *b=(unsigned char*)p;
    while(n--) *b++=v;
    return p;
}
extern "C" void *memcpy(void *p,const void *a,unsigned n){
    unsigned char *b=(unsigned char*)p;
    const unsigned char *s=(const unsigned char*)a;
    while(n--) *b++=*s++;
    return p;
}
static unsigned mode,dev,idx,err;
static int lstrcmpiW(const wchar_t*a,const wchar_t*b) {
    while(*a && *a==*b) {++a;++b;}
    return *a-*b;
}
static DWORD GetLastError(){return err;}
static HANDLE FindFirstStore(STOREINFO*s) {
    dev=0;
    s->szDeviceName=mode==2?L"DSK2:":L"DSK1:";
    s->dwBytesPerSector=mode==3?4096:512;
    s->dwPartitionCount=mode==4?4:mode==1?2:3;
    return 1;
}
static HANDLE OpenStore(const wchar_t*) {return mode==5?INVALID_HANDLE_VALUE:1;}
static bool FindNextStore(HANDLE, STOREINFO*s) {
    if(mode==1 && !dev++) {
        s->szDeviceName=L"DSK2:";s->dwPartitionCount=1;return true;
    }
    err=mode==6?5:259;return false;
}
static bool item(PARTINFO*p) {
    if(idx>2 || (mode==1 && !dev && idx==2)){
        err=mode==7?5:259;return false;
    }
    unsigned k=idx++;
    p->szVolumeName=k==0?L"DiskA":k==1?L"DiskA2":mode==8?L"DiskA":L"DiskA3";
    p->szPartitionName=k==0?L"Part00":k==1?L"Part01":mode==9?L"Part00":L"Part02";
    p->snNumSectors=k==0?524288:k==1?7340032:mode==10?131071:131072;
    p->bPartType=11;p->szFileSys=L"exfat.dll";return true;
}
static HANDLE FindFirstPartition(HANDLE,PARTINFO*p){
    idx=dev?2:0;return item(p)?1:INVALID_HANDLE_VALUE;
}
static bool FindNextPartition(HANDLE,PARTINFO*p){return item(p);}
static bool FindCloseStore(HANDLE){return mode!=11;}
static bool FindClosePartition(HANDLE){return mode!=12;}
static bool CloseHandle(HANDLE){return mode!=13;}
static bool GetDiskFreeSpaceExW(const wchar_t*,ULARGE_INTEGER*a,ULARGE_INTEGER*t,ULARGE_INTEGER*f){
    a->QuadPart=mode==14?4:2;t->QuadPart=mode==15?2:5;f->QuadPart=3;return true;
}
"""
END = r"""
extern "C" int probe(unsigned test) {
    mode=test;
    Volume v[]={{L"DiskA",L"",0,524288},{L"DiskA2",L"",0,7340032},{L"DiskA3",L"",0,131072}};
    observe_volume(v[0]);
    return v[0].queried && partition_inventory(v,3);
}
"""
if __name__=='__main__':
    cpp=(Path(__file__).resolve().parents[1]/'src/ce/experiments/ce_field_preflight.cpp').read_text()
    src=STUB+cpp[cpp.index('struct Volume'):cpp.index('static bool stock_model')]+END
    cpu,pc=compile_probe(src,flags=('-fshort-wchar','-fno-exceptions','-fno-rtti'),language='c++')
    for case in range(16):
        cpu.reg_write(UC_ARM_REG_SP,0x2fff0)
        cpu.reg_write(UC_ARM_REG_LR,0x2fff8)
        cpu.reg_write(UC_ARM_REG_R0,case)
        cpu.emu_start(pc,0x2fff8,count=80000)
        if cpu.reg_read(UC_ARM_REG_PC)!=0x2fff8 or cpu.reg_read(UC_ARM_REG_R0)!=int(case==0):
            raise RuntimeError(case)
    print('CE inventory ARM: valid profile accepted, 15 unsafe or indeterminate profiles rejected')
