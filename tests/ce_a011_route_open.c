/* Observe an actual synchronous acquire boundary in the ARM event fixture. */
#define exercise previous_route_tests
#include "ce_route165.c"
#undef exercise

static unsigned outcome, during, attempts, fail_reset, guide_calls;

I30Playback *i30_playback_acquire(void)
{
    ++attempts;
    during=held;
    unresolved=outcome==2;
    return outcome==0 ? &output : 0;
}

#ifdef CHECK_OPEN_OBSERVER
static int observe_reset(CE_HANDLE handle,uint32_t action)
{
    if (fail_reset && (unsigned)handle==MONITOR && action==2U) {
        fail_reset=0;
        return 0;
    }
    return EventModify(handle,action);
}
#ifdef CHECK_SPLIT_OPEN
#define OASIS_PC_RESERVE205 1
static I30Playback *i30_playback_acquire_guide(void)
{
    ++guide_calls;
    return i30_playback_acquire();
}
#endif
#define EventModify observe_reset
#include "../src/ce/experiments/route_acquire.h"
#undef EventModify
#else
static void acquire_route(Projection *v,int guide)
{
    (void)guide;
    v->audio_output=i30_playback_acquire();
    wave_lease77(v);
}
#endif

int exercise(void)
{
    for (unsigned usb=0;usb<2;usb++) {
        for (unsigned i=0;i<3;i++) {
            for (unsigned error_case=0;error_case<6;error_case++) {
                Projection v={.usb_audio=usb,.playback=1};
                unsigned route=usb ? USB : BT;
                failed=unresolved=denied=collision=0;
                if (error_case==4) collision=MONITOR;
                begin_route165(&v);
                if (held!=(error_case==4 ? LINK : (LINK|MONITOR|route))) return 1;
                attempts=0;
                outcome=i;
                if (error_case==1) denied=MONITOR;
                if (error_case==2) denied=WAVE;
                if (error_case==3) collision=WAVE;
                fail_reset=error_case==5;
                guide_calls=0;
#ifdef CHECK_SPLIT_OPEN
                acquire_route(&v,!usb);
                if (guide_calls!=!usb) return 7;
#else
                acquire_route(&v,0);
#endif
                if (during&MONITOR) return 2;
                if (attempts!=1 || (v.audio_output!=0)!=(i==0) || v.audio_focused) return 3;
                unsigned valid=i!=2 && error_case!=1 && error_case<4 &&
                               (i!=0 || (error_case!=2 && error_case!=3));
                unsigned expected=LINK|(valid ? (MONITOR|route|(i==0 ? WAVE : 0)) : 0);
                if (held!=expected || !!v.wave77!=(valid && !i)) return 4;
                if (!release_audio_output(&v) || (held&WAVE)) return 5;
                retire_monitor77(&v);
                clear61(&v.link61);
                if (live || held || bad || opens!=closes) return 6;
            }
        }
    }
    return 0;
}
