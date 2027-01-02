/* ARM-only fault and persistence tests for the same R16 preference code. */
#include <stdint.h>
typedef uint32_t U;
typedef uint16_t W;
typedef void *H;
enum { MEDIA63=16, REG_DWORD=4 };
static const W startup_key[]=L"Software\\I30\\GD13MY\\Home";
#define HOME_USER_REGISTRY ((H)1)
static struct { int8_t lab94; } settings55;
static U value, fault, writes, queries, opens, closes;
static int exists, present;
static int owns55(void){return fault!=1;}
static int save_guard62(void){return fault!=2;}
static int RegOpenKeyExW(H root,const W *key,U pad,U mode,H *k){
    if(root!=HOME_USER_REGISTRY || key!=startup_key || pad || mode || fault==3)return 5;
    if(!exists)return 2;
    *k=(H)2;
    ++opens;
    return 0;
}
static int RegCloseKey(H k){++closes;return k!=(H)2 || fault==4;}
static int RegCreateKeyExW(H root,const W *key,U a,U b,U c,U d,U e,H *k,U *disp){
    if(fault==5)return 5;
    exists=1;
    if(fault==6){present=1;value=2;}
    return RegOpenKeyExW(root,key,a,c,k);
}
static int RegSetValueExW(H k,const W *key,U zero,U t,const U *raw,U count){
    if(k!=(H)2 || zero || t!=REG_DWORD || count!=4 || fault==7)return 5;
    ++writes;
    if(fault!=8){present=1;value=*raw;}
    return 0;
}
static int RegQueryValueExW(H k,const W *key,U *unused,U *t,U *raw,U *n){
    ++queries;
    if(k!=(H)2 || *n!=4 || unused || fault==9)return 5;
    if(!present)return 2;
    *raw=value;
    *t=fault==10?1:REG_DWORD;
    *n=fault==11?2:4;
    return 0;
}
#include "../src/ce/experiments/lab94.h"
int exercise(void){
    if(read94()!=AUTO94 || !save94(0) || read94()!=ARM94)return 1;
    if(!save94(0) || !save94(2) || read94()!=(DSP94|FAST94))return 2;
    settings55.lab94=0;
    settings55.lab94=read94();
    if(settings55.lab94!=6 || interval94(MEDIA63,settings55.lab94)!=250 ||
       interval94(18,settings55.lab94)!=1000 || interval94(MEDIA63,-1)!=1000)return 3;
    if(!save94(0) || settings55.lab94!=4 || !save94(2) || settings55.lab94!=0)return 4;
    if(writes!=5 || opens!=closes || next94(-1,0)!=-1 || next94(0,3)!=-1)return 5;
    for(fault=1;fault<=11;fault++){
        value=0;
        settings55.lab94=0;
        writes=0;
        if(save94(0) || opens!=closes || writes!=(fault==8))return 10+fault;
    }
    fault=0;
    value=1;
    settings55.lab94=0;
    if(save94(0) || value!=1)return 22;
    for(value=0;value<256;value++){
        int valid=value<=6 && (value&3)!=3;
        if((read94()>=0)!=valid || (next94(value,0)>=0)!=valid)return 23;
    }
    value=0xffffffffU;
    return read94()!=-1 || opens!=closes || !queries;
}
