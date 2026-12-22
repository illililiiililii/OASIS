/* Use actual home helpers and bounded registry/event doubles. */
#include <stdint.h>
typedef unsigned U;
typedef unsigned short W;
typedef void *H;
#define HOME_USER_REGISTRY ((H)1)
enum { CE_ERROR_ALREADY_EXISTS=183, CE_WAIT_OBJECT_0=0, REG_DWORD=4 };
typedef struct { int routing61,thread,sleep_preview; } Settings55;
static Settings55 settings55;
static const W startup_key[]=L"Test";
static U active,opens,closed,invalid,value,writes,denied,exists,blocked;
static H CreateEventW(U a,U b,U c,const W *name){
    if(invalid)return 0;
    ++opens;
    return (H)(name[9]=='D'?4:name[10]=='W'?2:1);
}
static U GetLastError(void){return 183;}
static U WaitForSingleObject(H handle,U ms){return active&(U)handle?0:258;}
static int CloseHandle(H handle){closed++;return 1;}
static int allowed55(void){return !blocked;}
static int RegOpenKeyExW(H root,const W *key,U a,U b,H *out){
    *out=root; return exists ? 0:2;
}
static int RegQueryValueExW(H key,const W *path,U a,U *type,U *out,U *size){
    *out=value; *size=4; *type=4; return 0;
}
static int RegCloseKey(H key){return 0;}
static int RegCreateKeyExW(H root,const W *path,U a,U b,U c,U d,U e,H *key,U *n){
    *key=root;return 0;
}
static int RegSetValueExW(H key,const W *path,U a,U type,const U *data,U bytes){
    if(denied || type!=4 || bytes!=4)return 1;
    value=*data; exists=1; ++writes;return 0;
}
#include "../src/ce/experiments/panel61.h"
int exercise(void){
    const int states[]={0,1,0,2,0,3,0,4};
    for(active=0;active<8;active++) if(observe61()!=states[active])return 10+active;
    invalid=1;
    if(observe61()!=4 || opens!=closed)return 20;
    if(read_route61()!=0 || choose61(1) || choose61(4))return 21;
    blocked=1;
    if(choose61(0))return 22;
    blocked=0;settings55.thread=1;
    if(choose61(0))return 23;
    settings55.thread=0;
    if(writes || !choose61(0) || !choose61(1) || !choose61(2) ||
       !choose61(3) || !settings55.sleep_preview || writes!=3)return 24;
    if(value!=0x61310015 || read_route61()!=21)return 25;
    if(!choose61(0) || choose61(1) || !choose61(0) || read_route61()!=20)return 26;
    denied=1;
    if(choose61(2) || read_route61()!=20)return 27;
    denied=0;value=0x61310000;
    if(choose61(0) || writes!=5)return 28;
    value=0x61310003;
    if(read_route61()!=-1)return 29;
    value=0x61310020;
    return read_route61()!=-1 ? 30:0;
}
