#define OASIS_INTENT83 1
#include "../src/ce/experiments/source_volume.h"

static int change(SourceVolume *s,Audio54 *a,SourceView v,unsigned value,uint32_t t)
{
    v.in.user_volume=1;
    return volume_adjusted(s,a,v,value,t,12);
}

int exercise(void)
{
    _Static_assert(sizeof(SourceVolume)==24,"bounded memory");
    Audio54 a={0};
    SourceVolume s={0};
    SourceView usb={.in={.power=1,.owner=3,.safe_music=1,.route_known=1},
                    .sample=0,.controls=HOME_AV_USB|HOME_AV_MEDIA_READY|HOME_AV_PLAYING,
                    .limit=20};
    SourceView bt=usb;
    bt.controls=HOME_AV_BT|HOME_AV_MEDIA_READY|HOME_AV_PLAYING|(7U<<22);
    bt.in.owner=4;
    bt.in.bt=1;
#ifdef CHECK_VOLUME_LATE
    /* A delayed report within this same playback owner is not a clock
     * for a subsequent user adjustment. Still recheck the live route. */
    for(unsigned i=0;i<2;i++)for(unsigned wrap=0;wrap<2;wrap++){
        SourceView v=i ? bt : usb;
        unsigned kind=i ? 0x38U : 0xd6U;
        uint32_t now=wrap ? 2U : 100U;
        for(unsigned scenario=0;scenario<10;scenario++){
            SourceView live=v;
            s=(SourceVolume){0};
            begin54(&a,v.in.owner);
            if(!change(&s,&a,v,7,now-6) ||
               !volume_received(&s,&a,v,v.in.owner,kind,7,now-5) ||
               !change(&s,&a,v,11,now))return 90;
            if(scenario==3)live.in.reverse=1;
            if(scenario==4)live.in.warning=1;
            if(scenario==5)live.in.call=1;
            if(scenario==6)live.guidance=1;
            if(scenario==7)live.in.owner++;
            if(scenario==8)live.controls|=HOME_AV_PAUSED;
            uint32_t stale=scenario==1 ? now-7 : scenario==9 ? now+0x80000000U : now-3;
            if(volume_received(&s,&a,live,v.in.owner,kind,11,stale) ||
               s.value[i]!=7)return 91;
            if((scenario<3)!=!!s.waiting)return 92+scenario;
            if(a.observed[i].stamp!=((scenario==1 || scenario==9) ? now-5 : stale))return 101;
            if(volume_received(&s,&a,v,v.in.owner,kind,11,now+(scenario==2 ? 12 : 6))
               !=(scenario<2) || s.waiting)return 102+scenario;
            if(volume_remembered(&s,&a,v)!=(scenario<2 ? 11 : 7))return 111+scenario;
        }
    }
    return 0;
#endif
#ifdef CHECK_VOLUME_POWER
    for(unsigned power=0;power<3;power++){
        begin54(&a,3);
        s=(SourceVolume){0};
        if(!change(&s,&a,usb,5,1) || !volume_received(&s,&a,usb,3,0xd6,5,2) ||
           !change(&s,&a,usb,7,3))return 120;
        SourceView lost=usb;
        lost.in.power=power==0 ? 0 : power==1 ? 2 : 255;
        volume_review(&s,&a,lost,4);
        if(s.valid || s.waiting || volume_remembered(&s,&a,usb)!=-1)return 121+power;
    }
    return 0;
#endif
#ifdef CHECK_PREVIOUS_OWNER
    /* An old owner's delayed reply must neither confirm the new gesture
     * nor supply a clock for its observation window. */
    for(unsigned i=0;i<2;i++)for(unsigned wrap=0;wrap<2;wrap++){
        SourceView v=i ? bt : usb;
        unsigned kind=i ? 0x38U : 0xd6U;
        uint32_t now=wrap ? 0xfffffffcU : 100U;
        for(unsigned scenario=0;scenario<6;scenario++){
            SourceView live=v;
            s=(SourceVolume){0};
            begin54(&a,v.in.owner);
            if(!change(&s,&a,v,11,now))return 70;
            if(scenario==3)live.in.warning=1;
            if(scenario==4)live.in.power=0;
            if(scenario==5)live.in.owner++;
            uint32_t stale=scenario==1 ? now+12 : now-1;
            if(volume_received(&s,&a,live,v.in.owner-1,kind,11,stale) ||
               s.valid || a.observed[i].valid)return 71;
            if((scenario<3)!=!!s.waiting)return 72+scenario;
            if(volume_received(&s,&a,v,v.in.owner,kind,11,now+(scenario==2 ? 12 : 6))
               !=(scenario<2) || s.waiting)return 78+scenario;
            if(volume_remembered(&s,&a,v)!=(scenario<2 ? 11 : -1))return 84+scenario;
        }
    }
    return 0;
#endif
#ifdef CHECK_SOUND_SEQUENCE
    /* Replay the three getters from the .061 receive routine. In particular,
     * the ordinary getter tracks the last report even across routes. */
    begin54(&a,3);
    if(!change(&s,&a,usb,SOUND_MEDIA,10) ||
       !volume_received(&s,&a,usb,3,0xd6,SOUND_MEDIA,11))return 30;
    if(!change(&s,&a,usb,SOUND_BT,12) ||
       volume_received(&s,&a,usb,3,0x38,SOUND_BT,13) ||
       volume_remembered(&s,&a,usb)!=SOUND_MEDIA)return 31;
    begin54(&a,4);
    if(!change(&s,&a,bt,SOUND_BT,14) ||
       !volume_received(&s,&a,bt,4,0x38,SOUND_BT,15))return 32;
    if(!change(&s,&a,bt,SOUND_NAV,16) ||
       volume_received(&s,&a,bt,4,0xd1,SOUND_SHARED,17) ||
       volume_remembered(&s,&a,bt)!=SOUND_BT)return 33;
    begin54(&a,3);
    if(volume_remembered(&s,&a,usb)!=SOUND_MEDIA)return 34;
    return 0;
#endif
    begin54(&a,3);
    if(volume_received(&s,&a,usb,3,0xd6,12,1) || s.valid ||
       volume_adjusted(&s,&a,usb,12,1,12) || change(&s,&a,usb,21,1) ||
       !change(&s,&a,usb,12,2) || volume_remembered(&s,&a,usb)!=-1 ||
       !volume_received(&s,&a,usb,3,0xd6,12,3) ||
       volume_remembered(&s,&a,usb)!=12)return 1;
    if(!change(&s,&a,usb,14,4) || volume_received(&s,&a,usb,3,0xd1,14,5) ||
       volume_received(&s,&a,usb,3,0xd6,14,6) || volume_remembered(&s,&a,usb)!=12)return 2;
    begin54(&a,4);
    if(volume_remembered(&s,&a,bt)!=-1 || !change(&s,&a,bt,7,0xfffffffcU) ||
       !volume_received(&s,&a,bt,4,0x38,7,1) || volume_remembered(&s,&a,bt)!=7 ||
       volume_remembered(&s,&a,usb)!=-1)return 3;
    for(unsigned i=0;i<16;++i){
        SourceView v=bt;
        if(!change(&s,&a,bt,11,10+i*20))return 4;
        switch(i){
        case 0:v.in.warning=1;break;
        case 1:v.in.reverse=1;break;
        case 2:v.in.call=1;break;
        case 3:v.guidance=1;break;
        case 4:v.in.route_known=0;break;
        case 5:v.in.safe_music=0;break;
        case 6:v.in.bt=0;break;
        case 7:v.controls|=HOME_AV_PAUSED;break;
        case 8:v.controls|=HOME_AV_MEDIA_WAITING;break;
        case 9:v.controls|=HOME_AV_MUTED;break;
        case 10:v.muted=1;break;
        case 11:v.in.owner=5;break;
        case 12:v.controls^=1U<<22;break;
        case 13:v.in.user_volume=1;break;
        case 14:v.limit=0;break;
        case 15:v.controls=0;break;
        }
        volume_review(&s,&a,v,11+i*20);
        if(s.waiting || volume_received(&s,&a,bt,4,0x38,11,12+i*20) ||
           volume_remembered(&s,&a,bt)!=7)return 10+i;
    }
    if(!change(&s,&a,bt,19,400) || volume_received(&s,&a,bt,4,0x38,19,412) ||
       !change(&s,&a,bt,19,430) || volume_received(&s,&a,bt,4,0x38,19,430) ||
       !change(&s,&a,bt,19,450) || volume_received(&s,&a,bt,4,0x38,18,452) ||
       !change(&s,&a,bt,19,470) || volume_received(&s,&a,bt,3,0x38,19,471) ||
       volume_remembered(&s,&a,bt)!=-1 || s.value[AV54_BT]!=7)return 26;
    if(!expect54(&a,AV54_BT,19,472,12) || change(&s,&a,bt,19,473) ||
       volume_received(&s,&a,bt,4,0x38,19,474) || volume_remembered(&s,&a,bt)!=7)return 27;
    begin54(&a,5);
    usb.in.owner=5;
    if(volume_remembered(&s,&a,usb)!=12 || !change(&s,&a,usb,0,500) ||
       !volume_received(&s,&a,usb,5,0xd6,0,501) || volume_remembered(&s,&a,usb)!=0)return 28;
    /* In the actual AV publisher, a nonzero sample is reserved for radio.
     * Preserve the former mixed fixture as a counterexample. */
    for(unsigned i=0;i<10;++i){
        SourceView active=i<5 ? usb : bt;
        begin54(&a,active.in.owner);
        SourceView mixed=active;
        switch(i%5){
        case 0:mixed.sample=0x20000;break;
        case 1:mixed.sample=(0x81U<<16)|9450U;break;
        case 2:mixed.controls|=1U<<HOME_AV_PRESET_SHIFT;break;
        case 3:mixed.controls|=HOME_AV_CAN_MUTE;break;
        case 4:mixed.controls^=7U<<22;break;
        }
        unsigned t=520+i*20;
        if(volume_remembered(&s,&a,mixed)!=-1 || change(&s,&a,mixed,15,t))return 40+i;
        if(!change(&s,&a,active,15,t+1) ||
           volume_received(&s,&a,mixed,active.in.owner,i<5 ? 0xd6 : 0x38,15,t+2) ||
           s.waiting || volume_remembered(&s,&a,active)!=(i<5 ? 0 : 7))return 50+i;
    }
    usb.in.power=0;
    volume_review(&s,&a,usb,720);
    if(s.waiting || s.valid || s.value[AV54_BT])return 29;
    return 0;
}
