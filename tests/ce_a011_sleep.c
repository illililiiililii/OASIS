/* The paired observations come from the .061 LibSound ARM getters. */
#include "../src/ce/experiments/sleep_position.h"
_Static_assert(sizeof(SleepWatch)==20,"bounded position state");

static O53Plan review(Audio54 *a,O53Input i){
    O53Plan p;
    plan54(a,i,0,0,&p);
    return p;
}

int exercise(void)
{
    const SleepPosition samples[]={SOUND_SAMPLES};
    const SleepPosition start=samples[0], pos=samples[1], same=samples[2];
    const SleepPosition original=samples[3], knob=samples[4], balance=samples[5];
    SleepPosition out={0};
    SleepWatch saved={0};
    Audio54 audio={0};
    O53Input in={.owner=start.owner,.power=1,.route_known=1,.sleep_on=1};
    O53Plan plan=review(&audio,in);
    if(plan.direction!=O53_NORMAL ||
       sleep_save(&saved,&audio,in,plan,start,pos.fader)!=SLEEP_IGNORE)return 1;
    in.safe_sleep=1;
    plan=review(&audio,in);
    if(sleep_save(&saved,&audio,in,plan,start,start.fader)!=SLEEP_IGNORE)return 2;
    if(sleep_save(&saved,&audio,in,plan,start,pos.fader)!=SLEEP_SAVED)return 3;
    if(sleep_save(&saved,&audio,in,plan,pos,knob.fader)!=SLEEP_IGNORE)return 4;
    in.sleep_on=0;
    SleepWatch s=saved;
    if(sleep_observe(&s,&audio,in,start,0)!=SLEEP_IGNORE ||
       s.phase!=SLEEP_WAIT_POSITION)return 5;
    SleepPosition stale=pos;
    stale.stamp=start.stamp-1;
    if(sleep_observe(&s,&audio,in,stale,0)!=SLEEP_IGNORE)return 6;
    stale=pos;
    stale.owner++;
    if(sleep_observe(&s,&audio,in,stale,0)!=SLEEP_IGNORE)return 7;
    stale=pos;
    stale.valid=0;
    if(sleep_observe(&s,&audio,in,stale,0)!=SLEEP_IGNORE)return 8;
    stale.valid=2;
    if(sleep_observe(&s,&audio,in,stale,0)!=SLEEP_IGNORE)return 49;
    if(sleep_observe(&s,&audio,in,pos,0)!=SLEEP_MATCH || s.phase!=SLEEP_OBSERVED)return 9;
    SleepWatch active=s;
    if(sleep_original(&s,&audio,in,same,0,&out) || out.valid)return 10;
    in.sleep_off=1;
    if(review(&audio,in).direction!=O53_NORMAL)return 11;
    if(sleep_original(&s,&audio,in,same,0,&out) || out.valid)return 12;
    s=active;
    if(!sleep_original(&s,&audio,in,same,0,&out) || !out.valid ||
       out.owner!=start.owner || out.amp!=start.amp || out.fader!=start.fader ||
       out.balance!=start.balance || s.phase!=SLEEP_WAIT_ORIGINAL)return 13;
    SleepPosition duplicate=same;
    duplicate.stamp++;
    if(sleep_original(&s,&audio,in,duplicate,0,&out) || out.valid || out.owner)return 14;
    if(sleep_observe(&s,&audio,in,original,0)!=SLEEP_RESTORED ||
       s.phase || s.original.valid || s.original.owner)return 15;
    for(unsigned k=0;k<12;k++){
        Audio54 a=audio;
        O53Input i=in;
        SleepPosition r=same;
        s=active;
        out=start;
        switch(k){
            case 0:r=knob;break;
            case 1:r=balance;break;
            case 2:r.amp^=1;break;
            case 3:i.owner++;break;
            case 4:i.power=0;break;
            case 5:i.route_known=0;break;
            case 6:i.safe_sleep=0;break;
            case 7:break; /* direct user edit, identical readback */
            case 8:i.warning=1;break;
            case 9:i.reverse=1;break;
            case 10:i.call=1;break;
            case 11:i.call=i.bt=1;break;
        }
        review(&a,i);
        if(sleep_original(&s,&a,i,r,k==7,&out) || out.valid)return 16+k;
        if(k<8 && (s.phase || s.original.owner))return 28+k;
        if(k>=8 && s.phase!=SLEEP_OBSERVED)return 36+k;
    }
    return 0;
}
