/* Unknown status bytes must never establish or restore a SOUND position. */
#include "../src/ce/experiments/call_position.h"
#include "../src/ce/experiments/sleep_select.h"

int exercise(void)
{
    O53Plan plan;
    unsigned gain;
    SleepPosition original={7,10,0,8,12,1},out;
    CallCalibration cal={9,0,10,9,1};
    for(unsigned pass=0;pass<2;pass++){
        unsigned bad=pass ? 255 : 2;
        for(unsigned k=0;k<4;k++){
            Audio54 a={0};
            O53Input in={.owner=7,.power=1,.route_known=1,.reverse=1,
                         .safe_music=1,.preference=O53_SILENCE};
            if(k==0)in.power=bad;
            if(k==1)in.route_known=bad;
            if(k==2)in.reverse=bad;
            if(k==3)in.safe_music=bad;
            if(plan54(&a,in,40,9,&plan)!=100 || plan.music!=O53_KEEP)return 110+k;
        }
        for(unsigned k=0;k<5;k++){
            O53Input live={.owner=7,.power=1,.call=1,.bt=1,.route_known=1,.safe_driver=1};
            O53Input in=live;
            if(k==0)in.safe_driver=bad;
            if(k==1)in.power=bad;
            if(k==2)in.route_known=bad;
            if(k==3)in.call=bad;
            if(k==4)in.bt=bad;
            Audio54 a={0};
            CallWatch s={0};
            if(call_position(&s,&a,in,16,cal,original,10,1,0,40,&gain,&plan,&out)!=CALL_NONE ||
               s.phase || out.valid || plan.direction!=O53_NORMAL || gain!=100)return 10+k;
            if(call_position(&s,&a,live,16,cal,original,10,1,0,40,&gain,&plan,&out)!=CALL_PREVIEW ||
               !out.valid || plan.direction!=O53_DRIVER)return 20+k;
            SleepPosition seen=out;
            seen.stamp=11;
            if(call_position(&s,&a,live,16,cal,seen,11,0,0,40,&gain,&plan,&out)!=CALL_NONE ||
               s.phase!=CALL_OBSERVED)return 30+k;
            if(k!=3)in.call=0;
            seen.stamp++;
            if(call_position(&s,&a,in,16,cal,seen,12,0,0,40,&gain,&plan,&out)!=CALL_NONE ||
               s.phase || out.valid)return 40+k;
            live.call=0;
            seen.stamp++;
            if(call_position(&s,&a,live,16,cal,seen,13,0,0,40,&gain,&plan,&out)!=CALL_NONE ||
               s.phase || out.valid)return 50+k;
        }
        for(unsigned k=0;k<3;k++){
            O53Input live={.owner=7,.power=1,.route_known=1,.safe_sleep=1};
            O53Input in=live;
            if(k==0)in.safe_sleep=bad;
            if(k==1)in.power=bad;
            if(k==2)in.route_known=bad;
            Audio54 a={0};
            SleepChoice s={0};
            if(sleep_step(&s,&a,in,SLEEP_ENABLE,original,0,10,40,10,&plan,&gain,&out)!=SLEEP_NO_PAIR ||
               s.watch.phase || s.capture_pending || out.valid || plan.direction!=O53_NORMAL)return 60+k;
            if(sleep_step(&s,&a,live,SLEEP_ENABLE,original,0,10,40,10,&plan,&gain,&out)!=SLEEP_PREVIEW_PAIR ||
               !out.valid || plan.direction!=O53_SLEEP)return 70+k;
            SleepPosition seen=out;
            seen.stamp++;
            if(sleep_step(&s,&a,live,SLEEP_NO_TOUCH,seen,0,10,40,11,&plan,&gain,&out)!=SLEEP_NO_PAIR ||
               s.watch.phase!=SLEEP_OBSERVED)return 80+k;
            seen.stamp++;
            if(sleep_step(&s,&a,in,SLEEP_DISABLE,seen,0,10,40,12,&plan,&gain,&out)!=SLEEP_NO_PAIR ||
               s.watch.phase || s.restore_pending || out.valid)return 90+k;
            seen.stamp++;
            if(sleep_step(&s,&a,live,SLEEP_NO_TOUCH,seen,0,10,40,13,&plan,&gain,&out)!=SLEEP_NO_PAIR ||
               s.watch.phase || out.valid)return 100+k;
        }
    }
    return 0;
}
