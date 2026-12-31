/* Feature 16. In-memory panel registry and received paired SOUND samples.
 * No amplifier command or physical call. */
#define exercise old_panel
#include "ce_panel61.c"
#undef exercise
#include "../src/ce/experiments/call_position.h"
_Static_assert(sizeof(CallWatch)==28,"bounded volatile call state");

static int review(CallWatch *s,Audio54 *a,O53Input in,CallCalibration cal,
                  SleepPosition v,uint32_t now,int start,int edit,SleepPosition *out)
{
    O53Plan plan;
    unsigned gain;
    enum CallReview result=call_position(s,a,in,read_route61(),cal,v,now,start,edit,40,&gain,&plan,out);
    if(gain!=100)return -1;
    return result;
}

int exercise(void)
{
    const SleepPosition rows[]={SOUND_SAMPLES};
    SleepPosition original=rows[0],target=rows[5],out;
    uint32_t t=original.stamp;
    CallCalibration cal={91,original.amp,target.fader,target.balance,1};
    CallWatch s={0};
    Audio54 a={0};
    O53Input in={.owner=original.owner,.power=1,.call=1,.bt=1,.route_known=1,.safe_driver=1};
    if(read_route61()!=0 || review(&s,&a,in,cal,original,t,1,0,&out)!=CALL_NONE ||
       s.phase || out.valid)return 1;
    denied=1;
    if(choose61(2) || writes || read_route61())return 2;
    denied=0;
    if(!choose61(2) || writes!=1 || read_route61()!=16)return 3;
    /* Enabling mid-call does not arm an old contact or report. */
    if(review(&s,&a,in,cal,original,t,0,0,&out)!=CALL_NONE || out.valid)return 4;
    for(int bad=-1;bad<=33;++bad){
        call_preference(&a,bad);
        if(a.state.privacy_intent!=(bad>=16 && bad<=31 && (bad&3)!=3))return 5;
    }
    for(unsigned i=0;i<14;i++){
        O53Input p=in;
        CallCalibration c=cal;
        SleepPosition x=original;
        if(i==0)p.power=0;
        if(i==1)p.route_known=0;
        if(i==2)p.safe_driver=0;
        if(i==3)c.exclusive=0;
        if(i==4)c.session=0;
        if(i==5)p.bt=0;
        if(i==6)p.call=0;
        if(i==7)p.warning=1;
        if(i==8)p.reverse=1;
        if(i==9)x.stamp--;
        if(i==10)x.owner++;
        if(i==11)x.valid=0;
        if(i==12)c.amp^=1;
        if(review(&s,&a,p,c,x,t,1,i==13,&out)!=CALL_NONE || s.phase || out.valid)return 10+i;
    }
    if(review(&s,&a,in,cal,original,t,1,0,&out)!=CALL_PREVIEW ||
       !out.valid || !call_same_axes(out,cal.fader,cal.balance) ||
       s.phase!=CALL_WAIT_PAIR)return 25;
    target.stamp=t+1;
    if(review(&s,&a,in,cal,target,t+1,0,0,&out)!=CALL_NONE || out.valid ||
       s.phase!=CALL_OBSERVED)return 26;
    CallWatch saved=s;
    Audio54 owner=a;
    for(unsigned i=0;i<10;i++){
        O53Input p=in;
        CallCalibration c=cal;
        SleepPosition x=target;
        s=saved;a=owner;
        p.call=0;
        if(i==0)p.power=0;
        if(i==1)p.route_known=0;
        if(i==2)p.safe_driver=0;
        if(i==3)c.exclusive=0;
        if(i==4)c.session++;
        if(i==5)p.owner++;
        if(i==6)x.amp^=1;
        if(i==7)x.fader=original.fader;
        if(i==8)x.balance=original.balance;
        x.stamp=t+2;
        if(review(&s,&a,p,c,x,t+2,0,i==9,&out)!=CALL_NONE || out.valid || s.phase)return 30+i;
    }
    /* A second call can start on the same BT connection. No old pair
     * may be offered to it even if the endpoint token was reused. */
    for(unsigned i=0;i<4;i++){
        s=saved;a=owner;
        O53Input event=in;
        SleepPosition active=target;
        active.stamp=t+2;
        if(i){
            event.call=0;
            event.warning=i==1;
            active.valid=i!=2;
            int prior=review(&s,&a,event,cal,active,t+2,0,0,&out);
            if(prior!=(i==3 ? CALL_RESTORE : CALL_NONE))return 60+i;
        }
        active.stamp=t+3;
        active.valid=i!=2;
        if(review(&s,&a,in,cal,active,t+3,1,0,&out)!=CALL_NONE || out.valid)return 64+i;
        event=in;
        event.call=0;
        active.valid=1;
        active.stamp=t+4;
        if(review(&s,&a,event,cal,active,t+4,0,0,&out)!=CALL_NONE ||
           out.valid || s.phase)return 68+i;
    }
    /* A failed setting read is not a request to turn the feature off. */
    U known=value;
    value=0x61310003;
    s=saved;a=owner;
    target.stamp=t+2;
    if(review(&s,&a,in,cal,target,t+2,0,0,&out)!=CALL_NONE || out.valid || s.phase)return 48;
    value=known;
    for(unsigned k=0;k<2;k++){
        s=saved;a=owner;
        O53Input end=in;
        if(k==0)end.call=0;
        else if(!choose61(2) || read_route61()!=0 || writes!=2)return 40;
        target.stamp=t+2;
        end.warning=k==0;end.reverse=k==1;
        if(review(&s,&a,end,cal,target,t+2,0,0,&out)!=CALL_NONE || out.valid)return 41;
        end.warning=end.reverse=0;
        if(review(&s,&a,end,cal,target,t+2,0,0,&out)!=CALL_NONE || out.valid)return 42;
        if(review(&s,&a,end,cal,target,t+3,0,0,&out)!=CALL_NONE || out.valid)return 43;
        target.stamp=t+4;
        if(review(&s,&a,end,cal,target,t+4,0,0,&out)!=CALL_RESTORE ||
           !out.valid || !call_same_axes(out,original.fader,original.balance) ||
           s.phase!=CALL_WAIT_RESTORE)return 44;
        target.stamp=t+5;
        if(review(&s,&a,end,cal,target,t+5,0,0,&out)!=CALL_NONE || out.valid)return 45;
        original.stamp=t+6;
        if(review(&s,&a,end,cal,original,t+6,0,0,&out)!=CALL_RESTORED ||
           out.valid || s.phase)return 46;
    }
    return writes==2 && !settings55.sleep_preview ? 0 : 47;
}
