/* Feature 13. Consume an accepted panel change once. This read-only
 * coordinator never submits a position or claims that an amp applied it. */
#ifndef OASIS_SLEEP_SELECT_H
#define OASIS_SLEEP_SELECT_H
#include "sleep_position.h"

enum SleepSelection { SLEEP_NO_TOUCH, SLEEP_ENABLE, SLEEP_DISABLE };
enum SleepDecision { SLEEP_NO_PAIR, SLEEP_PREVIEW_PAIR, SLEEP_RESTORE_PAIR };
typedef struct {
    SleepWatch watch;
    uint8_t restore_pending, capture_pending, reenable_pending;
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
    /* now identifies the serialized AV event, not a freshness timeout.
     * A cached position attached to a press or a redraw is not a new
     * paired getter observation. Never restamp it as current. */
    if (current.stamp!=now) current.valid=0;
    /* A saved position is valid only for the same calibrated target.
     * Drop even a deferred OFF or a pending re-enable when that changes.
     * An old readback must not restore a setting for a different profile. */
    if (w->phase && calibrated!=w->requested) {
        *s=(SleepChoice){0};
        return SLEEP_NO_PAIR;
    }
    if (in.sleep_on) s->restore_pending=0;
    if (w->phase) {
        /* A second ON can arrive before the previous OFF has been
         * confirmed. Never save the adjusted pair as the baseline. */
        if (w->phase!=SLEEP_WAIT_ORIGINAL || user_edit || !sleep_safe(a,in) ||
            plan->direction!=O53_SLEEP ||
            now-w->stamp>=0x80000000U)
            s->reenable_pending=0;
        else if (in.sleep_on && now!=w->stamp)
            s->reenable_pending=1;
        if (in.sleep_off && w->phase!=SLEEP_WAIT_ORIGINAL) s->restore_pending=1;
        /* A call, warning or reverse can postpone a deliberate off action.
         * Even after it ends, a fresh matching readback is mandatory. */
        if (s->restore_pending && !a->state.sleep) {
            if (sleep_original(w,a,in,current,user_edit,pair)) {
                s->restore_pending=0;
                return SLEEP_RESTORE_PAIR;
            }
        } else {
            int report=sleep_observe(w,a,in,current,user_edit);
            if (s->reenable_pending && report==SLEEP_RESTORED) {
                s->reenable_pending=0;
                /* Only this fresh, confirmed original can resolve the press.
                 * Do not replay a setting change through plan54. */
                in.sleep_on=1;
                if (sleep_save(w,a,in,*plan,current,calibrated)==SLEEP_SAVED) {
                    *pair=current;
                    pair->fader=calibrated;
                    return SLEEP_PREVIEW_PAIR;
                }
            }
            if (in.sleep_on && s->reenable_pending && w->phase==SLEEP_WAIT_ORIGINAL)
                w->stamp=now; /* fence out a late report from before the press */
        }
        if (!w->phase) s->restore_pending=s->reenable_pending=0;
        return SLEEP_NO_PAIR;
    }
    s->restore_pending=0;
    if (in.sleep_on && !user_edit && sleep_safe(a,in) && plan->direction==O53_SLEEP) {
        s->capture_pending=1;
        w->original.owner=in.owner;
        w->stamp=now;
        w->requested=calibrated;
    }
    if (!s->capture_pending) return SLEEP_NO_PAIR;
    if (user_edit || !sleep_safe(a,in) || plan->direction!=O53_SLEEP ||
        w->original.owner!=in.owner || w->requested!=calibrated || now-w->stamp>=0x80000000U) {
        sleep_forget(w);
        s->capture_pending=0;
        return SLEEP_NO_PAIR;
    }
    if (current.valid!=1 || current.owner!=in.owner || (!in.sleep_on && now==w->stamp))
        return SLEEP_NO_PAIR;
    /* Resolve the original press once. Never arm a second policy change. */
    s->capture_pending=0;
    sleep_forget(w);
    in.sleep_on=1;
    if (sleep_save(w,a,in,*plan,current,calibrated)==SLEEP_SAVED) {
        *pair=current;
        pair->fader=calibrated;
        return SLEEP_PREVIEW_PAIR;
    }
    return SLEEP_NO_PAIR;
}
#endif
