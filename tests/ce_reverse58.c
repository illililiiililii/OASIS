/* No vehicle control. Exercise only isolated PCM ahead of the shared mix. */
#include "../src/ce/experiments/audio54.h"
#define OASIS_REVERSE58 1
#include "../src/ce/experiments/ce_pcm_mix.h"
static int16_t stereo[1920], nav[320], warning[320], out[1920];
int exercise(void)
{
    for (int i=0;i<1920;i++) stereo[i]=i&1 ? -12000 : 12000;
    for (int i=0;i<320;i++) { nav[i]=500; warning[i]=1200; }
    Audio54 state={0};
    O53Plan plan;
    O53Input i={.power=1,.owner=1,.reverse=1,.route_known=1,.safe_music=1,.preference=O53_SILENCE};
    unsigned gain=plan54(&state,i,50,10,&plan);
    I30MixState initial={0};
    I30MixState proposed=mix_render_gain(initial,stereo,nav,warning,out,gain);
    for (int k=0;k<1920;k++) if (out[k]!=1700) return 1;
    if (initial.attenuation || proposed.attenuation!=960) return 2;
    i.preference=O53_DUCK;
    gain=plan54(&state,i,50,11,&plan);
    mix_render_gain(proposed,stereo,nav,warning,out,gain);
    if (out[0]!=3200 || out[1]!=200) return 3;
    i.user_volume=1;
    for(int k=0;k<2;k++) {
        gain=plan54(&state,i,50,12+k,&plan);
        mix_render_gain(initial,stereo,0,warning,out,gain);
        if (out[0]!=13200 || out[1]!=-10800) return 4;
        i.user_volume=0;
    }
    i.reverse=0;
    plan54(&state,i,50,14,&plan);
    i.reverse=i.warning=1;
    if (plan54(&state,i,50,15,&plan)!=100) return 5;
    i.warning=i.safe_music=0;
    if (plan54(&state,i,50,16,&plan)!=100) return 6;
    return 0;
}
