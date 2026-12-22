#include "../src/ce/experiments/audio54.h"
int exercise(void)
{
    Audio54 a={0};
    O53Input i={.owner=3,.power=1,.route_known=1,.safe_music=1,.bt=1,
                .safe_sleep=1,.safe_driver=1,.preference=O53_DUCK};
    O53Plan p;
    begin54(&a,3);
    if (!expect54(&a,AV54_GENERAL,12,UINT32_MAX-7,16) ||
        report54(&a,3,0x38,7,UINT32_MAX-6)!=OBSERVED54 ||
        report54(&a,3,0xd1,18,UINT32_MAX-5)!=OBSERVED54 ||
        report54(&a,3,0xd6,12,2)!=CONSISTENT54 ||
        report54(&a,3,0xd6,3,UINT32_MAX)!=IGNORED54 ||
        a.observed[0].value!=12 || a.observed[1].value!=7 || a.observed[2].value!=18) return 1;
    if (!expect54(&a,AV54_BT,15,20,10) || expect54(&a,AV54_NAV,16,21,10) ||
        report54(&a,3,0x38,15,30)!=OBSERVED54 || a.pending ||
        !expect54(&a,AV54_BT,15,40,10) || report54(&a,3,0x38,14,41)!=CHANGED54) return 2;
    a.state.privacy_intent=i.sleep_on=1;
    if (plan54(&a,i,70,42,&p)!=100 || p.direction!=O53_SLEEP) return 3;
    i.sleep_on=0;
    i.call=1;
    plan54(&a,i,70,43,&p);
    if (p.direction!=O53_DRIVER) return 4;
    i.reverse=1;
    if (plan54(&a,i,70,44,&p)!=100 || p.direction!=O53_NORMAL) return 5;
    i.call=0;
    if (plan54(&a,i,70,45,&p)!=30 || p.direction!=O53_NORMAL) return 6;
    i.warning=1;
    if (plan54(&a,i,70,46,&p)!=100) return 7;
    i.warning=0;
    i.preference=O53_SILENCE;
    if (plan54(&a,i,70,47,&p)!=0 || !expect54(&a,0,8,47,10)) return 8;
    i.user_volume=1;
    if (plan54(&a,i,70,48,&p)!=100 || a.pending) return 9;
    i.user_volume=0;
    if (plan54(&a,i,70,49,&p)!=100) return 10;
    i.owner++;
    if (plan54(&a,i,70,50,&p)!=100 || report54(&a,3,0xd6,8,51)!=IGNORED54 ||
        a.observed[0].valid) return 11;
    i.reverse=0;
    plan54(&a,i,70,52,&p);
    if (p.direction!=O53_SLEEP) return 12;
    i.power=0;
    plan54(&a,i,70,53,&p);
    if (a.state.sleep || !a.state.privacy_intent || a.epoch || p.direction) return 13;
    return 0;
}
