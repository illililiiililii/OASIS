/* Read-only SOUND position tracking for the ACC-scoped rear sleep preference.
 * The caller supplies a verified media-only capability and calibrated position.
 * No bus access, amplifier writes, polling, persistence or assumed axis polarity. */
#ifndef OASIS_SLEEP_POSITION_H
#define OASIS_SLEEP_POSITION_H
#include "audio54.h"

typedef struct {
    uint32_t owner, stamp;
    uint8_t amp, fader, balance, valid;
} SleepPosition;

enum SleepPhase {
    SLEEP_EMPTY, SLEEP_WAIT_POSITION, SLEEP_OBSERVED, SLEEP_WAIT_ORIGINAL
};
typedef struct {
    SleepPosition original;
    uint32_t stamp;
    uint8_t requested, phase;
} SleepWatch;

enum SleepReport {
    SLEEP_IGNORE, SLEEP_SAVED, SLEEP_MATCH, SLEEP_CHANGED, SLEEP_RESTORED
};

static inline void sleep_forget(SleepWatch *s)
{
    *s=(SleepWatch){0};
}

static inline int sleep_expected(const SleepWatch *s,SleepPosition current)
{
    return current.amp==s->original.amp && current.balance==s->original.balance &&
           (current.fader==s->requested ||
            (s->phase==SLEEP_WAIT_ORIGINAL && current.fader==s->original.fader));
}

static inline int sleep_safe(const Audio54 *a,O53Input in)
{
    return a->epoch && a->epoch==in.owner && a->state.owner==in.owner &&
           in.power==1 && in.route_known==1 && in.safe_sleep==1 &&
           !in.call && !in.warning && !in.reverse;
}

/* Call after plan54. Only an explicit new selection can capture an original.
 * User position edits are distinct from media volume changes. */
static inline int sleep_save(SleepWatch *s,const Audio54 *a,O53Input in,O53Plan plan,
                             SleepPosition current,uint8_t requested)
{
    if (s->phase || !in.sleep_on || in.sleep_off || !a->state.sleep ||
        plan.direction!=O53_SLEEP || !sleep_safe(a,in) ||
        current.valid!=1 || current.owner!=in.owner || current.amp>1 ||
        current.fader==requested) return SLEEP_IGNORE;
    s->original=current;
    s->stamp=current.stamp;
    s->requested=requested;
    s->phase=SLEEP_WAIT_POSITION;
    return SLEEP_SAVED;
}

/* Consume a single paired getter snapshot. Never combine the two axes
 * from different reports. Old reports cannot acknowledge a new selection. */
static inline int sleep_observe(SleepWatch *s,const Audio54 *a,O53Input in,
                                SleepPosition current,int user_edit)
{
    if (!s->phase) return SLEEP_IGNORE;
    if (in.power!=1 || in.route_known!=1 || in.safe_sleep!=1 || user_edit ||
        a->epoch!=s->original.owner || in.owner!=a->epoch ||
        a->state.owner!=a->epoch) {
        sleep_forget(s);
        return SLEEP_CHANGED;
    }
    uint32_t age=current.stamp-s->stamp;
    if (current.valid!=1 || current.owner!=in.owner || !age || age>=0x80000000U)
        return SLEEP_IGNORE;
    s->stamp=current.stamp;
    if (sleep_expected(s,current)) {
        /* A temporary route may happen to report the requested position.
         * Consume its stamp so a redraw cannot confirm it after return.
         * Unexpected edits still invalidate the saved position below. */
        if (in.call || in.warning || in.reverse) return SLEEP_IGNORE;
        if (current.fader==s->requested) {
            if (s->phase==SLEEP_WAIT_POSITION) s->phase=SLEEP_OBSERVED;
            return SLEEP_MATCH;
        }
        if (current.fader==s->original.fader && s->phase==SLEEP_WAIT_ORIGINAL) {
            sleep_forget(s);
            return SLEEP_RESTORED;
        }
    }
    /* External adjustment or a different amplifier. Never undo it. */
    sleep_forget(s);
    return SLEEP_CHANGED;
}

/* Expose the saved pair once, only after a fresh confirmation of both
 * current axes. This does not send anything or assert that restoration ran. */
static inline int sleep_original(SleepWatch *s,const Audio54 *a,O53Input in,
                                 SleepPosition current,int user_edit,SleepPosition *out)
{
    int report=sleep_observe(s,a,in,current,user_edit);
    if (!out) return 0;
    *out=(SleepPosition){0};
    if (report!=SLEEP_MATCH || s->phase!=SLEEP_OBSERVED ||
        a->state.sleep || !sleep_safe(a,in)) return 0;
    *out=s->original;
    s->phase=SLEEP_WAIT_ORIGINAL;
    return 1;
}
#endif
