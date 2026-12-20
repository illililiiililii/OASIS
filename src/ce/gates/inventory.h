/* Read selected machine configuration, never user, account or connection values. */
#include "gate.h"
extern int RegOpenKeyExW(H,const W*,U,U,H*);
extern int RegEnumKeyExW(H,U,W*,U*,U*,W*,U*,void*);
extern int RegQueryValueExW(H,const W*,U*,U*,void*,U*);
extern int RegCloseKey(H);
#define HKLM ((H)0x80000002U)

static void value(H key_handle,const W *name){
    union {U n;W w[260];} data={0};
    U type=0,bytes=sizeof(data);
    if(RegQueryValueExW(key_handle,name,0,&type,&data,&bytes))return;
    str(" ");wide(name,80);str("=");
    if(type==4 && bytes==4)num(data.n);
    else if(type==1 && !(bytes&1) && bytes<=sizeof(data))wide(data.w,bytes/2);
    else str("unsupported");
}

static void group(const W *path){
    H root;
    str("REG ");wide(path,120);
    if(RegOpenKeyExW(HKLM,path,0,0,&root)){str(" unavailable");end();return;}
    end();
    for(U i=0;i<256;i++){
        W name[128]={0};U n=128;
        int rc=RegEnumKeyExW(root,i,name,&n,0,0,0,0);
        if(rc==259)break;
        if(rc || n>=128){str("REG_ENUM_INCOMPLETE");end();break;}
        H sub;
        if(RegOpenKeyExW(root,name,0,0,&sub))continue;
        str("NODE ");wide(name,n);
        value(sub,L"Name");value(sub,L"Key");value(sub,L"Dll");value(sub,L"Prefix");
        value(sub,L"Index");value(sub,L"Order");end();
        RegCloseKey(sub);
        if(i==255){str("REG_LIMIT");end();}
    }
    RegCloseKey(root);
}
static void drivers(void){
    group(L"Drivers\\Active");
    group(L"Drivers\\BuiltIn");
}
