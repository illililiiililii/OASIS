/* Feature 13. Consume an accepted panel change once. This read-only
 * coordinator never submits a position or claims that an amp applied it. */
#ifndef OASIS_SLEEP_SELECT_H
#define OASIS_SLEEP_SELECT_H
#include "sleep_position.h"

enum SleepSelection { SLEEP_NO_TOUCH, SLEEP_ENABLE, SLEEP_DISABLE };
enum SleepDecision { SLEEP_NO_PAIR, SLEEP_PREVIEW_PAIR, SLEEP_RESTORE_PAIR };
typedef struct {
    SleepWatch watch;
    uint8_t restore_pending;
} SleepChoice;

/* Supply the actual post-toggle value only if choose61(3) succeeded.
 * A persisted preference or a redraw must never arm a new request. */
static inline enum SleepSelection sleep_selection(int accepted,int enabled)
{
    if (accepted!=1 || (enabled!=0 && enabled!=1)) return SLEEP_NO_TOUCH;
    return enabled ? SLEEP_ENABLE : SLEEP_DISABLE;
}

/* Once per serialized AV event. plan54 remains the sole owner of the
 * general media policy. A position must come from a paired observation
 * for this source and a separately verified, media-only calibration. */
static inline enum SleepDecision sleep_step(SleepChoice *s,Audio54 *a,O53Input in,
    enum SleepSelection change,SleepPosition current,int user_edit,uint8_t calibrated,
    unsigned reduction,uint32_t now,O53Plan *plan,unsigned *gain,SleepPosition *pair)
{
    *pair=(SleepPosition){0};
    in.sleep_on=change==SLEEP_ENABLE;
    in.sleep_off=change==SLEEP_DISABLE;
    *gain=plan54(a,in,reduction,now,plan);
    SleepWatch *w=&s->watch;
    if (in.sleep_on) s->restore_pending=0;
    if (w->phase) {
        if (in.sleep_off && w->phase!=SLEEP_WAIT_ORIGINAL) s->restore_pending=1;
        /* A call, warning or reverse can postpone a deliberate off action.
         * Even after it ends, a fresh matching readback is mandatory. */
        if (s->restore_pending && !a->state.sleep) {
            if (sleep_original(w,a,in,current,user_edit,pair)) {
                s->restore_pending=0;
                return SLEEP_RESTORE_PAIR;
            }
        } else {
            sleep_observe(w,a,in,current,user_edit);
        }
        if (!w->phase) s->restore_pending=0;
        return SLEEP_NO_PAIR;
    }
    s->restore_pending=0;
    if (!user_edit && sleep_save(w,a,in,*plan,current,calibrated)==SLEEP_SAVED) {
        *pair=current;
        pair->fader=calibrated;
        return SLEEP_PREVIEW_PAIR;
    }
    return SLEEP_NO_PAIR;
}
#endif
