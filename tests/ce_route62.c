#include "../src/ce/experiments/route62.h"
#include "../src/ce/experiments/idle62.h"
int exercise(void)
{
    for(unsigned mask=0;mask<64;++mask) {
        int parked=mask&1, visible=mask&2, live=mask&4, safe=mask&8, ready=mask&16, busy=mask&32;
        for(unsigned op=0;op<5;op++) {
            int r=route62_action(op,parked,visible,live,safe,ready,busy);
            if((!live||!safe||!op||op>3) && r)return 1;
            if(r==O62_KEY && (!visible||parked||!ready||busy||op!=O62_KEY))return 2;
            if(r==O62_RESUME && (!parked||visible||op==O62_QUERY))return 3;
            if(r==O62_PARKED && (!parked||visible||op!=O62_QUERY))return 4;
            if(op==O62_KEY && visible && !parked && !busy && live && safe && ready && r!=O62_KEY)return 5;
            if((op==O62_KEY||op==O62_RESUME) && parked && !visible && !busy && live && safe && r!=O62_RESUME)return 6;
        }
    }
    Idle62 q;
    q.serial=0;
    quiet62(&q,0,0);
    uint32_t t=0xfffff000u;
    if(quiet62(&q,t,1)||quiet62(&q,t+6999,1))return 7;
    if(quiet62(&q,t+7000,1)!=0x80000001u || quiet62(&q,t+16000,1))return 8;
    uint8_t echo[8]={0,12,8,129,128,128,128,8};
    for(unsigned i=0;i<8;i++){
        echo[i]^=1;
        if(echo62(&q,echo,8))return 9;
        echo[i]^=1;
        if(echo62(&q,echo,i))return 10;
    }
    if(!echo62(&q,echo,8)||echo62(&q,echo,8))return 11;
    if(quiet62(&q,t+17000,1)!=0x80000002u||echo62(&q,echo,8))return 12;
    if(quiet62(&q,t+17001,0)||q.pending||q.armed)return 13;
    echo[3]=130;
    if(echo62(&q,echo,8)||quiet62(&q,t+40000,1))return 14;
    if(quiet62(&q,t+47000,1)!=0x80000003u)return 15;
    return 0;
}
