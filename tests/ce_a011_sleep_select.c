/* Actual panel row dispatch, in-memory API doubles, paired .061 getters. */
#define exercise old_panel
#include "ce_panel61.c"
#undef exercise
#include "../src/ce/experiments/sleep_select.h"
_Static_assert(sizeof(SleepChoice)==24,"bounded, volatile preference");

static enum SleepSelection touch(void)
{
    int accepted=choose61(3);
    return sleep_selection(accepted,settings55.sleep_preview);
}

int exercise(void)
{
    const SleepPosition rows[]={SOUND_SAMPLES};
    const SleepPosition initial=rows[0], front=rows[1];
    SleepPosition readback=rows[2],out;
    SleepChoice saved={0};
    Audio54 audio={0};
    O53Input input={.owner=initial.owner,.power=1,.route_known=1,.safe_sleep=1};
    unsigned gain;
    O53Plan plan;
    blocked=1;
    if(touch()!=SLEEP_NO_TOUCH || settings55.sleep_preview)return 1;
    blocked=0;
    if(sleep_selection(1,2)!=SLEEP_NO_TOUCH || sleep_selection(2,1)!=SLEEP_NO_TOUCH)return 2;
#define REVIEW(step,reading,edit) sleep_step(&s,&a,in,step,reading,edit,front.fader,40,reading.stamp,&plan,&gain,&out)
    SleepChoice s=saved;
    Audio54 a=audio;
    O53Input in=input;
    if(REVIEW(touch(),initial,0)!=SLEEP_PREVIEW_PAIR || !out.valid ||
       out.fader!=front.fader || out.balance!=initial.balance || !settings55.sleep_preview ||
       plan.direction!=O53_SLEEP || gain!=100)return 3;
    if(REVIEW(SLEEP_NO_TOUCH,front,0)!=SLEEP_NO_PAIR || out.valid ||
       s.watch.phase!=SLEEP_OBSERVED)return 4;
    saved=s;audio=a;
#ifdef A011_SLEEP_CALIBRATION
    /* The current pair may still match the old profile even though the
     * calibrated target is now different. Never revive the old choice. */
    for(unsigned k=0;k<5;k++){
        s=saved;a=audio;in=input;settings55.sleep_preview=1;
        readback=rows[2];
        if(k==1)s.watch.phase=SLEEP_WAIT_POSITION;
        if(k==2){
            in.reverse=1;
            if(REVIEW(touch(),readback,0)!=SLEEP_NO_PAIR || !s.restore_pending)return 140;
        }
        if(k==3 || k==4){
            if(REVIEW(touch(),readback,0)!=SLEEP_RESTORE_PAIR || !out.valid)return 141;
            if(k==4){
                readback.stamp++;
                if(REVIEW(touch(),readback,0)!=SLEEP_NO_PAIR || !s.reenable_pending)return 142;
            }
        }
        in=input;
        readback.stamp++;
        if(sleep_step(&s,&a,in,k<2 ? touch() : SLEEP_NO_TOUCH,readback,0,
                      front.fader+1,40,readback.stamp,&plan,&gain,&out)!=SLEEP_NO_PAIR ||
           out.valid || s.watch.phase || s.restore_pending || s.capture_pending ||
           s.reenable_pending || s.watch.original.owner)return 143+k;
        readback.stamp++;
        if(REVIEW(SLEEP_NO_TOUCH,readback,0)!=SLEEP_NO_PAIR || out.valid)return 148+k;
        readback=initial;readback.stamp=rows[2].stamp+5;
        if(REVIEW(SLEEP_NO_TOUCH,readback,0)!=SLEEP_NO_PAIR || out.valid)return 153+k;
        if(k==4){
            readback.stamp++;
            if(REVIEW(touch(),readback,0)!=SLEEP_NO_PAIR || out.valid)return 158;
        }
        readback.stamp++;
        if(REVIEW(touch(),readback,0)!=SLEEP_PREVIEW_PAIR || !out.valid ||
           out.fader!=front.fader || out.balance!=initial.balance)return 159+k;
    }
    return writes || exists || opens!=closed ? 164 : 0;
#endif
#ifdef A011_SLEEP_REPEAT
    /* The second ON may coincide with, or precede, the delayed confirmation
     * of the first OFF. It must not use the temporary front pair as a baseline. */
    for(unsigned k=0;k<13;k++){
        s=saved;a=audio;in=input;settings55.sleep_preview=1;
        readback=rows[2];
        if(REVIEW(touch(),readback,0)!=SLEEP_RESTORE_PAIR || !out.valid ||
           s.watch.phase!=SLEEP_WAIT_ORIGINAL || settings55.sleep_preview)return 100;
        SleepPosition echo=initial;
        echo.stamp=readback.stamp+1;
        if(k){
            readback.stamp++;
            if(REVIEW(touch(),readback,0)!=SLEEP_NO_PAIR || out.valid ||
               !settings55.sleep_preview)return 101;
            echo.stamp++;
        }
        if(k>=2){
            if(k==2)in.warning=1;
            if(k==3)in.call=1;
            if(k==4)in.reverse=1;
            if(k==5)in.power=0;
            if(k==6)in.route_known=0;
            if(k==7)in.safe_sleep=0;
            if(k==8)in.owner++;
            if(k==9)readback.amp^=1;
            readback.stamp++;
            uint8_t selection=k==12 ? front.fader+1 : front.fader;
            if(sleep_step(&s,&a,in,k==10 ? touch() : SLEEP_NO_TOUCH,readback,k==11,
                          selection,40,readback.stamp,&plan,&gain,&out)!=SLEEP_NO_PAIR ||
               out.valid || s.reenable_pending)return 102+k;
            in=input;
            echo.stamp++;
        }
        enum SleepDecision result=REVIEW(k ? SLEEP_NO_TOUCH : touch(),echo,0);
        if(k<2){
            if(result!=SLEEP_PREVIEW_PAIR || !out.valid || out.fader!=front.fader ||
               out.balance!=initial.balance || s.watch.phase!=SLEEP_WAIT_POSITION ||
               s.watch.original.stamp!=echo.stamp || s.watch.original.fader!=initial.fader)
                return 115+k;
            readback=front;readback.stamp=echo.stamp+1;
            if(REVIEW(SLEEP_NO_TOUCH,readback,0)!=SLEEP_NO_PAIR || out.valid ||
               s.watch.phase!=SLEEP_OBSERVED)return 117;
            readback.stamp++;
            if(REVIEW(touch(),readback,0)!=SLEEP_RESTORE_PAIR || !out.valid ||
               out.fader!=initial.fader || out.balance!=initial.balance)return 118;
        }else if(result!=SLEEP_NO_PAIR || out.valid)return 119+k;
        echo.stamp+=3;
        if(REVIEW(SLEEP_NO_TOUCH,echo,0)!=SLEEP_NO_PAIR || out.valid)return 132;
    }
    /* Re-enable without a sample. A delayed pair from before that press
     * and a report at the same stamp as the press must not re-arm it. */
    s=saved;a=audio;in=input;settings55.sleep_preview=1;
    readback=rows[2];
    if(REVIEW(touch(),readback,0)!=SLEEP_RESTORE_PAIR)return 134;
    uint32_t press=readback.stamp+3;
    if(sleep_step(&s,&a,in,touch(),readback,0,front.fader,40,press,&plan,&gain,&out)
       !=SLEEP_NO_PAIR || out.valid || !s.reenable_pending)return 135;
    readback=initial;
    readback.stamp=press;
    if(REVIEW(SLEEP_NO_TOUCH,readback,0)!=SLEEP_NO_PAIR || out.valid ||
       !s.reenable_pending)return 138;
    readback.stamp=press-1;
    if(sleep_step(&s,&a,in,SLEEP_NO_TOUCH,readback,0,front.fader,40,press+1,&plan,&gain,&out)
       !=SLEEP_NO_PAIR || out.valid || !s.reenable_pending)return 136;
    readback.stamp=press+2;
    if(REVIEW(SLEEP_NO_TOUCH,readback,0)!=SLEEP_PREVIEW_PAIR || !out.valid ||
       s.reenable_pending || s.watch.original.stamp!=readback.stamp)return 137;
    return writes || exists || opens!=closed ? 133 : 0;
#endif
    for(unsigned k=0;k<9;k++){
        s=saved;a=audio;in=input;settings55.sleep_preview=1;
        readback=rows[2];
        if(k==0)in.call=in.bt=1;
        else if(k==1)in.warning=1;
        else if(k==2){in.reverse=in.safe_music=1;in.preference=O53_DUCK;}
        else in.call=1;
        if(REVIEW(touch(),readback,0)!=SLEEP_NO_PAIR || out.valid || !s.restore_pending ||
           settings55.sleep_preview || plan.direction!=O53_NORMAL || gain!=(k==2?60:100))return 5+k;
        in=input;
        /* A redraw with the same sample cannot be a return confirmation. */
        if(REVIEW(SLEEP_NO_TOUCH,readback,0)!=SLEEP_NO_PAIR || out.valid)return 14+k;
        readback.stamp++;
        if(k==3)in.owner++;
        if(k==4)in.power=0;
        if(k==5)in.safe_sleep=0;
        if(k==6)readback.balance++;
        if(k==7)readback.amp^=1;
        enum SleepDecision d=REVIEW(SLEEP_NO_TOUCH,readback,k==8);
        if(s.restore_pending)return 23+k;
        if(k>=3){
            if(d!=SLEEP_NO_PAIR || out.valid || s.watch.phase)return 32+k;
            continue;
        }
        if(d!=SLEEP_RESTORE_PAIR || !out.valid || out.fader!=initial.fader ||
           out.balance!=initial.balance || out.amp!=initial.amp ||
           s.watch.phase!=SLEEP_WAIT_ORIGINAL)return 41+k;
        readback.stamp++;
        if(REVIEW(SLEEP_NO_TOUCH,readback,0)!=SLEEP_NO_PAIR || out.valid ||
           s.watch.phase!=SLEEP_WAIT_ORIGINAL)return 44+k;
        readback=rows[3];
        if(REVIEW(SLEEP_NO_TOUCH,readback,0)!=SLEEP_NO_PAIR || s.watch.phase || out.valid)return 47+k;
    }
    /* A temporary position during an interruption does not prove that
     * the media position changed. Consume the timestamp, not the reply. */
    for(unsigned k=0;k<3;k++){
        s=saved; a=audio; in=input; settings55.sleep_preview=1;
        readback=rows[2];
        if(REVIEW(touch(),readback,0)!=SLEEP_RESTORE_PAIR || !out.valid)return 51+k;
        readback=rows[3];
        if(k==0)in.call=in.bt=1;
        else if(k==1)in.warning=1;
        else in.reverse=1;
        if(REVIEW(SLEEP_NO_TOUCH,readback,0)!=SLEEP_NO_PAIR || out.valid ||
           s.watch.phase!=SLEEP_WAIT_ORIGINAL)return 54+k;
        in=input;
        if(REVIEW(SLEEP_NO_TOUCH,readback,0)!=SLEEP_NO_PAIR ||
           s.watch.phase!=SLEEP_WAIT_ORIGINAL)return 57+k;
        readback.stamp++;
        if(REVIEW(SLEEP_NO_TOUCH,readback,0)!=SLEEP_NO_PAIR ||
           s.watch.phase || out.valid)return 60+k;
        s=saved;s.watch.phase=SLEEP_WAIT_POSITION;a=audio;in=input;
        in.call=k==0;in.warning=k==1;in.reverse=k==2;
        readback=rows[2];
        if(REVIEW(SLEEP_NO_TOUCH,readback,0)!=SLEEP_NO_PAIR ||
           s.watch.phase!=SLEEP_WAIT_POSITION)return 63+k;
        in=input;readback.stamp++;
        if(REVIEW(SLEEP_NO_TOUCH,readback,0)!=SLEEP_NO_PAIR ||
           s.watch.phase!=SLEEP_OBSERVED)return 66+k;
    }
    /* A paired value sampled before a toggle cannot be the baseline,
     * even if it is newer than the last position we happened to see. */
#define AT(step,r,t) sleep_step(&s,&a,in,step,r,0,front.fader,40,t,&plan,&gain,&out)
    for(unsigned k=0;k<9;k++){
        s=(SleepChoice){0};a=(Audio54){0};in=input;settings55.sleep_preview=0;
        uint32_t now=initial.stamp+1;
        if(AT(touch(),initial,now)!=SLEEP_NO_PAIR || out.valid || s.watch.phase)return 70;
        if(AT(SLEEP_NO_TOUCH,initial,now+1)!=SLEEP_NO_PAIR || out.valid)return 71;
        if(k==1)in.owner++;
        if(k==2)in.warning=1;
        if(k==3)in.call=1;
        if(k==4)in.reverse=1;
        if(k==5)in.safe_sleep=0;
        if(k==6)in.power=0;
        if(k==7)in.route_known=0;
        readback=initial;readback.stamp=now+2;
        if(k){
            if(REVIEW(SLEEP_NO_TOUCH,readback,k==8)!=SLEEP_NO_PAIR || out.valid)return 72+k;
            in=input;readback.stamp++;
            if(REVIEW(SLEEP_NO_TOUCH,readback,0)!=SLEEP_NO_PAIR || out.valid)return 81+k;
        }else if(REVIEW(SLEEP_NO_TOUCH,readback,0)!=SLEEP_PREVIEW_PAIR ||
                 out.balance!=initial.balance || out.fader!=front.fader || !out.valid)return 90;
    }
    s=saved;a=audio;in=input;settings55.sleep_preview=1;
    readback=rows[2];
    if(AT(touch(),readback,readback.stamp+2)!=SLEEP_NO_PAIR || out.valid ||
       !s.restore_pending)return 91;
    readback.stamp++;
    if(AT(SLEEP_NO_TOUCH,readback,readback.stamp+2)!=SLEEP_NO_PAIR || out.valid)return 92;
    readback.stamp+=3;
    if(REVIEW(SLEEP_NO_TOUCH,readback,0)!=SLEEP_RESTORE_PAIR || !out.valid ||
       out.fader!=initial.fader || out.balance!=initial.balance)return 93;
    if(writes || exists || opens!=closed)return 50;
    return 0;
}
