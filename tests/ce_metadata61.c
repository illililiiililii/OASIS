/* Real callback, bounded conversion/event doubles. Do not model a BT link. */
#include "../src/ce/gd13my_home_bt.c"
BtOwner bt_owner;
int32_t InterlockedCompareExchange(volatile int32_t *p,int32_t v,int32_t c){
    int32_t old=*p;
    if(old==c)*p=v;
    return old;
}
int32_t InterlockedExchange(volatile int32_t *p,int32_t v){
    int32_t old=*p;*p=v;return old;
}
int MultiByteToWideChar(unsigned cp,unsigned flags,const char *p,int n,CE_WCHAR *out,int cap){
    if(cp!=65001 || flags || n>cap || *p=='!')return 0;
    for(int i=0;i<n;i++)out[i]=p[i]=='#'?0xac00:(unsigned char)p[i];
    return n;
}
int exercise(void){
    BtOwner *b=&bt_owner;
    oasis_bt_metadata(2,"X");
    if(b->caption[0])return 1;
    oasis_bt_metadata(1,"#");
    oasis_bt_metadata(2,"XX");
    if(b->caption[0]!=0xac00 || b->caption[1]!=31 || b->caption[3]!='X')return 2;
    b->changed=0;
    oasis_bt_metadata(2,"");
#ifdef OASIS_BT61
    if(b->caption[1] || !b->changed || b->caption[0]!=0xac00)return 3;
    b->changed=0;
    oasis_bt_metadata(2,"");
    if(b->changed)return 4;
    oasis_bt_metadata(2,"artist");
    oasis_bt_metadata(2,"!");
    if(b->caption[1] || b->caption[0]!=0xac00 || b->lock)return 5;
    oasis_bt_metadata(1,"new");
    if(b->caption[0]!='n' || b->caption[3])return 6;
#else
    if(b->caption[1]!=31 || b->changed)return 7;
#endif
    return 0;
}
