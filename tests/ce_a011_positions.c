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
    /* A fresh media read can arrive between hang-up and the HFP return.
     * It must not complete an OFF while the return path still has a lease. */
    STEP(POSITION_MEDIA,0,front,0,SLEEP_NO_TOUCH,0);
    if(d.pair.valid || !w.media.restore_pending || w.call.phase!=CALL_OBSERVED)return 19;
    STEP(POSITION_HFP,91,target,0,SLEEP_NO_TOUCH,0);
    if(d.call!=CALL_RESTORE || !d.pair.valid || d.pair.fader!=base.fader ||
       d.pair.balance!=base.balance || !w.media.restore_pending)return 11;
    STEP(POSITION_MEDIA,0,front,0,SLEEP_NO_TOUCH,0);
    if(d.pair.valid || !w.media.restore_pending || w.call.phase!=CALL_WAIT_RESTORE)return 20;
    PositionWatches held=w;
    Audio54 pending=a;
    STEP(POSITION_MEDIA,0,old,0,SLEEP_NO_TOUCH,0);
    if(d.pair.valid || w.media.watch.phase || w.media.restore_pending)return 21;
    w=held; a=pending;
    STEP(POSITION_MEDIA,0,front,1,SLEEP_NO_TOUCH,0);
    if(d.pair.valid || w.media.watch.phase || w.media.restore_pending)return 22;
    w=held; a=pending;
    STEP(POSITION_MEDIA,0,front,0,SLEEP_NO_TOUCH,0);
    if(d.pair.valid || !w.media.restore_pending)return 23;
    --t;
    STEP(POSITION_HFP,91,base,0,SLEEP_NO_TOUCH,0);
    if(d.call!=CALL_RESTORED || d.pair.valid || w.call.phase || !w.media.restore_pending)return 12;
    --t;
    STEP(POSITION_MEDIA,0,front,0,SLEEP_NO_TOUCH,0);
    if(d.pair.valid || !w.media.restore_pending)return 24;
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
    /* Restart only the volatile model and retain the emulated user hive.
     * No press, owner or saved axes may cross this boundary. */
    if(change()!=SLEEP_ENABLE || !settings55.sleep_preview || writes!=1)return 25;
    w=(PositionWatches){0}; a=(Audio54){0}; settings55=(Settings55){0};
    settings55.routing61=read_route61();
    if(settings55.routing61!=16 || settings55.sleep_preview)return 26;
    in.owner=old.owner;
    STEP(POSITION_MEDIA,0,front,0,SLEEP_NO_TOUCH,0);
    if(d.pair.valid || a.state.sleep || !a.state.privacy_intent)return 27;
    in.call=1;
    STEP(POSITION_HFP,91,base,0,SLEEP_NO_TOUCH,1);
    if(d.call!=CALL_PREVIEW || d.pair.balance!=target.balance)return 28;
    STEP(POSITION_HFP,91,target,0,SLEEP_NO_TOUCH,0);
    if(w.call.phase!=CALL_OBSERVED || d.pair.valid)return 29;
    if(!choose61(2) || read_route61() || writes!=2)return 30;
    STEP(POSITION_HFP,91,target,0,SLEEP_NO_TOUCH,0);
    if(d.call!=CALL_RESTORE || !d.pair.valid || d.pair.balance!=base.balance)return 31;
    STEP(POSITION_HFP,91,base,0,SLEEP_NO_TOUCH,0);
    if(d.call!=CALL_RESTORED || d.pair.valid || w.call.phase)return 32;
    return 0;
}
