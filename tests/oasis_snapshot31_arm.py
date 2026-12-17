"""Execute the CE inventory/content control flow with synthetic CryptoAPI and file handles."""
from pathlib import Path
from unicorn.arm_const import UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0
from oasis_field31_arm import STUB, compile_probe

API = r"""
#define NULL 0
#define PROV_RSA_AES 24
#define CRYPT_VERIFYCONTEXT 0xf0000000U
#define CRYPT_SILENT 64
#define GENERIC_READ 0x80000000U
#define FILE_SHARE_READ 1
#define OPEN_EXISTING 3
#define CALG_SHA_256 0x800c
#define HP_HASHVAL 2
typedef DWORD HCRYPTPROV;
typedef DWORD HCRYPTHASH;
typedef unsigned char BYTE;
static unsigned fault,live,hashes,contexts,done;
static bool CryptAcquireContextW(DWORD*h,int,int,DWORD type,DWORD flags){
    if(fault==1 || type!=24 || flags!=0xf0000040U) return false;
    *h=++contexts;return true;
}
static bool CryptReleaseContext(DWORD,DWORD){--contexts;return fault!=2;}
static bool CryptCreateHash(DWORD,DWORD alg,int,int,DWORD*h){
    if(fault==3 || alg!=0x800c || live!=119)return false;
    *h=++hashes;return true;
}
static bool CryptDestroyHash(DWORD){--hashes;++done;return fault!=4;}
static bool CryptHashData(DWORD,BYTE*,DWORD n,int){return fault!=5 && n==1;}
static bool CryptGetHashParam(DWORD,int,BYTE*b,DWORD*n,int){
    memset(b,0,32);
    if(fault==6 && done==118)b[31]=1;
    if(fault==7)*n=31;
    return fault!=8;
}
static HANDLE CreateFileW(const wchar_t*,DWORD access,DWORD share,int,int how,int,int){
    if(access!=GENERIC_READ || share!=1 || how!=3 || (fault==9 && live==118))return ~0u;
    return 10+(++live);
}
static DWORD GetFileSize(HANDLE,DWORD*hi){
    *hi=fault==10;
    return (fault==11 && done==119)?2:1;
}
static bool ReadFile(HANDLE,BYTE*,DWORD n,DWORD*got,int){
    *got=fault==12?0:n;return fault!=13;
}
"""
END = r"""
static bool inspect_paths(){return fault!=15;}
static bool first_install_software(){return fault!=16;}
static bool stock_model(){return fault!=17;}
extern "C" int probe(unsigned test){
    fault=test;done=0;
    mode=test==18?8:0;
    Volume v[]={{L"DiskA",L"",0,524288},{L"DiskA2",L"",0,7340032},{L"DiskA3",L"",0,131072}};
    for(unsigned i=0;i<3;i++) observe_volume(v[i]);
    if(test==19) v[2].free.QuadPart++;
    bool ok=stock_snapshot(v);
    if(live || hashes || contexts || (ok && done!=119))return 2;
    return ok;
}
"""
if __name__=='__main__':
    cpp=(Path(__file__).resolve().parents[1]/'src/ce/experiments/ce_field_preflight.cpp').read_text()
    head=STUB.replace('static bool CloseHandle(HANDLE){return mode!=13;}', '')
    manifest='static const Member stock[119]={'+','.join(['{L"x",1,{0}}']*119)+'};\n#define MIN_DISKA 2U'
    src=head+API+'static bool CloseHandle(HANDLE h){if(h>1)--live;return fault!=14 || h==1;}\n'
    # Store handle 1 must not be confused with the first retained file.
    src+=cpp[cpp.index('struct Volume'):cpp.index('static bool stock_model()\n{')].replace('#include "stock30.h"',manifest)+END
    cpu,pc=compile_probe(src,flags=('-fshort-wchar','-fno-exceptions','-fno-rtti'),language='c++')
    for case in range(20):
        cpu.reg_write(UC_ARM_REG_SP,0x2fff0)
        cpu.reg_write(UC_ARM_REG_LR,0x2fff8)
        cpu.reg_write(UC_ARM_REG_R0,case)
        cpu.emu_start(pc,0x2fff8,count=500000)
        if cpu.reg_read(UC_ARM_REG_PC)!=0x2fff8 or cpu.reg_read(UC_ARM_REG_R0)!=int(case==0):
            raise RuntimeError(case,cpu.reg_read(UC_ARM_REG_R0))
    print('CE snapshot ARM: one valid control and 19 denied conditions. Synthetic API only.')
