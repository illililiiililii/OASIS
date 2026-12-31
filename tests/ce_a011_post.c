/* ARM-only boundary checks. All counts are local, no device. */
#include <stdint.h>
#define OASIS_PC_RESERVE205
#define OASIS_PC_IDLE191
#define SHARED_AUDIO_PERIOD_MS 20U
enum { STREAMING=3, PROJECTED=7 };
typedef struct {
    uint32_t external91,input_bound,audio_focused,audio_output,shared_audio,guidance_state,
             audio_state,close_pending,goodbye_sent,output_preempted,window,granted_focus,shared_audio_tick;
    uint64_t shared_audio_time,busy_deadline;
} Projection;
static uint32_t now,elapsed,action,calls,attempts,checks,surface;
static uint32_t GetTickCount(void){return now;}
static uint32_t i30_projection_surface(void){return surface;}
static int poll_touch(Projection *v)
{
    ++calls;
    now+=elapsed;
    switch(action){
    case 1:return 0;
    case 2:v->audio_focused=0;break;
    case 3:v->audio_output=0;break;
    case 4:v->shared_audio=0;break;
    case 5:v->guidance_state=0;break;
    case 6:v->audio_state=STREAMING;break;
    case 7:v->close_pending=1;break;
    case 8:v->goodbye_sent=1;break;
    case 9:v->output_preempted=1;break;
    case 10:v->window=0;break;
    case 11:v->granted_focus=0;break;
    case 12:v->busy_deadline=0;break;
    case 13:surface=9;break;
    }
    return 1;
}

static int yield_preempted_audio(Projection *v)
{
    ++checks;
    if(action==14)return 0;
    if(action==15)v->audio_output=0;
    if(action==16)v->audio_focused=0;
    if(action==17)v->busy_deadline=0;
    return 1;
}

static int pump_shared_audio(Projection *v)
{
    (void)v;
    ++attempts;
    return action!=18;
}

static int poll(Projection *video)
{
#include "../src/ce/experiments/prompt_after_touch.inc"
}

static int one(unsigned mode,unsigned delay,unsigned age,unsigned wrap)
{
    calls=attempts=checks=0;
    surface=1;
    now=wrap ? 0xfffffff0U : 1000;
    elapsed=delay;
    action=mode;
    Projection v={.external91=mode!=19,.busy_deadline=mode==20 ? 0 : 1250,
                  .input_bound=mode!=21,.audio_focused=1,.audio_output=1,.shared_audio=1,
                  .guidance_state=STREAMING,.window=1,.granted_focus=PROJECTED,
                  .shared_audio_time=1000,.shared_audio_tick=now-age};
    int ok=poll(&v);
    int eligible=delay>=20 && delay+age<250;
    int recheck=eligible && (!mode || (mode>=13 && mode<=18));
    int retry=eligible && (mode==0 || mode==18);
    return calls==1 && checks==(unsigned)recheck && attempts==(unsigned)retry &&
           ok==(mode!=1 && !(mode==14 && recheck) && !(mode==18 && retry)) &&
           v.shared_audio_time==1000 && (!v.busy_deadline || v.busy_deadline==1250);
}

int exercise(void)
{
    for(unsigned wrap=0;wrap<2;++wrap){
        for(unsigned mode=0;mode<22;++mode)
            if(!one(mode,21,0,wrap))return 10+mode;
        if(!one(0,19,0,wrap) || !one(0,20,0,wrap) || !one(0,100,149,wrap) ||
           !one(0,100,150,wrap) || !one(0,100,151,wrap))return 40;
    }
    return 0;
}
