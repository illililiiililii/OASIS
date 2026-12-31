/* Exercise both settings through the real selection code and RAM registry. */
#define exercise old_panel
#include "ce_panel61.c"
#undef exercise
#include "../src/ce/experiments/sound_position.h"
_Static_assert(sizeof(PositionWatches)==52,"volatile position state");

static enum SleepSelection change(void)
{
    int accepted=choose61(3);
    return sleep_selection(accepted,settings55.sleep_preview);
}

int exercise(void)
{
    const SleepPosition rows[]={SOUND_SAMPLES};
    SleepPosition old=rows[0],front=rows[1],base=rows[4],target=rows[5];
    uint32_t t=old.stamp;
    CallCalibration cal={91,old.amp,target.fader,target.balance,1};
    PositionWatches w={0};
    Audio54 a={0};
    O53Input in={.owner=old.owner,.power=1,.bt=1,.route_known=1,.safe_sleep=1,
                 .safe_driver=1,.safe_music=1,.preference=O53_DUCK};
    PositionDecision d;
    if(!choose61(2) || read_route61()!=16)return 1;
#define STEP(src,id,snapshot,edit,press,start) do { \
        PositionObservation r={src,id,snapshot,edit}; r.axes.stamp=t; \
        d=position_step(&w,&a,in,read_route61(),press,front.fader,cal,r,start,40,t); \
        ++t; if(d.media && d.call)return 2; \
    } while(0)
    STEP(POSITION_MEDIA,0,old,0,change(),0);
    if(d.media!=SLEEP_PREVIEW_PAIR || !d.pair.valid || d.pair.fader!=front.fader)return 3;
    STEP(POSITION_MEDIA,0,front,0,SLEEP_NO_TOUCH,0);
    if(w.media.watch.phase!=SLEEP_OBSERVED || d.pair.valid)return 4;
    in.call=1;
    STEP(POSITION_HFP,91,base,0,SLEEP_NO_TOUCH,1);
    if(d.call!=CALL_PREVIEW || d.pair.balance!=target.balance || !d.pair.valid ||
       w.media.watch.phase!=SLEEP_OBSERVED || d.plan.direction!=O53_DRIVER)return 5;
    STEP(POSITION_HFP,91,target,0,change(),0);
    if(d.pair.valid || !w.media.restore_pending || w.call.phase!=CALL_OBSERVED)return 6;
    in.call=0;
    in.warning=1;
    STEP(POSITION_HFP,91,target,0,SLEEP_NO_TOUCH,0);
    if(d.pair.valid || d.music_gain!=100 || d.plan.direction!=O53_NORMAL)return 7;
    in.warning=0;
    in.reverse=1;
    STEP(POSITION_MEDIA,0,front,0,SLEEP_NO_TOUCH,0);
    if(d.pair.valid || d.music_gain!=60 || !w.media.restore_pending)return 8;
    in.reverse=0;
    STEP(POSITION_HFP,90,target,0,SLEEP_NO_TOUCH,0);
    if(d.pair.valid || w.call.phase!=CALL_OBSERVED)return 9;
    STEP(POSITION_UNKNOWN,0,front,0,SLEEP_NO_TOUCH,0);
    if(d.pair.valid || w.media.watch.phase!=SLEEP_OBSERVED)return 10;
    STEP(POSITION_HFP,91,target,0,SLEEP_NO_TOUCH,0);
    if(d.call!=CALL_RESTORE || !d.pair.valid || d.pair.fader!=base.fader ||
       d.pair.balance!=base.balance || !w.media.restore_pending)return 11;
    STEP(POSITION_HFP,91,base,0,SLEEP_NO_TOUCH,0);
    if(d.call!=CALL_RESTORED || d.pair.valid || w.call.phase || !w.media.restore_pending)return 12;
    STEP(POSITION_HFP,91,front,0,SLEEP_NO_TOUCH,0);
    if(d.pair.valid || !w.media.restore_pending)return 13;
    STEP(POSITION_MEDIA,91,front,0,SLEEP_NO_TOUCH,0);
    if(d.pair.valid || !w.media.restore_pending)return 14;
    PositionWatches saved=w;
    Audio54 baseline=a;
    STEP(POSITION_MEDIA,0,front,0,SLEEP_NO_TOUCH,0);
    if(d.media!=SLEEP_RESTORE_PAIR || !d.pair.valid || d.pair.fader!=old.fader ||
       d.pair.balance!=old.balance || d.music_gain!=100)return 15;
    STEP(POSITION_MEDIA,0,old,0,SLEEP_NO_TOUCH,0);
    if(w.media.watch.phase || d.pair.valid)return 16;
    w=saved; a=baseline;
    STEP(POSITION_UNKNOWN,0,front,1,SLEEP_NO_TOUCH,0);
    STEP(POSITION_MEDIA,0,front,0,SLEEP_NO_TOUCH,0);
    if(w.media.watch.phase || d.pair.valid)return 17;
    w=saved; a=baseline; in.owner++;
    STEP(POSITION_MEDIA,0,front,0,SLEEP_NO_TOUCH,0);
    if(w.media.watch.phase || d.pair.valid)return 18;
    return 0;
}
