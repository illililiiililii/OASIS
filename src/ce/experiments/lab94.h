/* R16 enhanced settings. A stored preference is never a grant to use DMA.
 * Bit 2 selects faster updates on the media status page only. */
enum { LAB94=19, TAB94=13, AUTO94=0, ARM94=1, DSP94=2, FAST94=4 };
#ifdef OASIS_PERSIST94
#include "storage94.h"
#else
static const W pref94[]=L"Experimental94";
static int query94(H key,int missing){
    U value=~0u,type=0,n=sizeof(value);
    int rc=RegQueryValueExW(key,pref94,0,&type,&value,&n);
    if(rc==2)return missing;
    return !rc && type==REG_DWORD && n==sizeof(value) && value<=6 && (value&3)!=3 ?
        (int)value : -1;
}
static int read94(void){
    H k;
    int rc=RegOpenKeyExW(HOME_USER_REGISTRY,startup_key,0,0,&k);
    if(rc)return rc==2 ? AUTO94 : -1;
    int value=query94(k,AUTO94);
    return RegCloseKey(k) ? -1 : value;
}
#endif
static int next94(int value,int row){
    if(value<0 || value>6 || (value&3)==3)return -1;
    if(row==2)return value^FAST94;
    if(row!=0)return -1;
    return (value&3)==DSP94 ? value&FAST94 : value+1;
}
static int save94(int row){
#ifdef OASIS_PERSIST94
    int old=settings55.lab94;
    int next=next94(old,row);
    if(next<0 || !owns55() || !save_guard62())return 0;
    int ok=change94(old,next);
    settings55.lab94=read94();
    return ok && settings55.lab94==next;
#else
    H k;
    U created;
    int old=settings55.lab94;
    U next=next94(old,row);
    if(next>6 || !owns55() || !save_guard62() || read94()!=old ||
       RegCreateKeyExW(HOME_USER_REGISTRY,startup_key,0,0,0,0,0,&k,&created))return 0;
    int ok=owns55() && save_guard62() && query94(k,AUTO94)==old &&
           !RegSetValueExW(k,pref94,0,REG_DWORD,&next,sizeof(next)) &&
           query94(k,-1)==(int)next;
    if(RegCloseKey(k))ok=0;
    settings55.lab94=read94();
    return ok && settings55.lab94==(int)next;
#endif
}
static U interval94(unsigned page,int settings){
    return page==MEDIA63 && settings>=0 && (settings&FAST94) ? 250U : 1000U;
}
