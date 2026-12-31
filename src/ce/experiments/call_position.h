/* Feature 16, read-only HFP position review. No global SOUND writes.
 * A session-specific, calibrated call-only path must be independently proven.
 * A generic B5 position report alone cannot establish that path. */
#ifndef OASIS_CALL_POSITION_H
#define OASIS_CALL_POSITION_H
#include "sleep_position.h"

typedef struct {
    uint32_t session;
    uint8_t amp, fader, balance, exclusive;
} CallCalibration;

enum CallPhase { CALL_EMPTY, CALL_WAIT_PAIR, CALL_OBSERVED, CALL_WAIT_RESTORE };
enum CallReview { CALL_NONE, CALL_PREVIEW, CALL_RESTORE, CALL_RESTORED };

typedef struct {
    SleepPosition original;
    CallCalibration target;
    uint32_t stamp;
    uint8_t phase;
} CallWatch;

/* Use only the settings read-back, never the button event or an unchecked
 * preference value. Feed plan54 once on the AV thread after this update. */
static inline int call_preference(Audio54 *audio,int routing)
{
    int known=routing>=0 && routing<=31 && (routing&3)!=3;
    audio->state.privacy_intent=known && (routing&16)!=0;
    return known;
}

static inline int call_same_axes(SleepPosition v,unsigned fader,unsigned balance)
{
    return v.fader==fader && v.balance==balance;
}

/* The session token refers to a provisionally verified HFP endpoint. Its
 * final readback must precede returning that endpoint to ordinary media.
 * Only a new call edge can take the original position. */
static inline enum CallReview call_after_plan(CallWatch *s,const Audio54 *a,
    O53Input in,int known,CallCalibration cal,SleepPosition v,uint32_t now,
    int started,int user_edit,const O53Plan *decision,SleepPosition *pair)
{
    *pair=(SleepPosition){0};
    /* Losing the preference or the exclusive endpoint is not an OFF
     * request. Never offer the old pair to a possibly different owner. */
    /* A new call edge can reuse the same HFP endpoint, e.g. call waiting.
     * Invalidate an outstanding restore even without a fresh position.
     * Never capture the preceding call's adjusted axes as a new baseline. */
    if ((started && s->phase) || !known || in.power!=1 || !in.owner ||
        a->epoch!=in.owner || a->state.owner!=in.owner ||
        in.route_known!=1 || in.bt!=1 || in.call>1 || in.safe_driver!=1 || cal.exclusive!=1 ||
        !cal.session || cal.amp>1 || user_edit ||
        (s->phase && (s->original.owner!=in.owner || s->target.session!=cal.session ||
          s->target.amp!=cal.amp || s->target.fader!=cal.fader ||
          s->target.balance!=cal.balance))) {
        *s=(CallWatch){0};
        return CALL_NONE;
    }
    if (v.valid!=1 || v.owner!=in.owner || v.stamp!=now ||
        (s->phase && (now==s->stamp || now-s->stamp>=0x80000000U)))return CALL_NONE;
    if (v.amp!=cal.amp) {
        *s=(CallWatch){0};
        return CALL_NONE;
    }
    int target=call_same_axes(v,cal.fader,cal.balance);
    if (!s->phase) {
        if (started!=1 || !in.call || !a->state.call || !a->state.privacy_intent ||
            in.reverse || in.warning || decision->direction!=O53_DRIVER || target)return CALL_NONE;
        *s=(CallWatch){v,cal,now,CALL_WAIT_PAIR};
        *pair=v;
        pair->fader=cal.fader;
        pair->balance=cal.balance;
        return CALL_PREVIEW;
    }
    s->stamp=now;
    /* Consume protected reports without treating them as HFP confirmations. */
    if (in.warning || in.reverse)return CALL_NONE;
    if (!target) {
        int restored=s->phase==CALL_WAIT_RESTORE &&
            call_same_axes(v,s->original.fader,s->original.balance);
        *s=(CallWatch){0};
        return restored ? CALL_RESTORED : CALL_NONE;
    }
    if (s->phase==CALL_WAIT_RESTORE)return CALL_NONE;
    s->phase=CALL_OBSERVED;
    if (in.call && a->state.privacy_intent)return CALL_NONE;
    *pair=s->original;
    s->phase=CALL_WAIT_RESTORE;
    return CALL_RESTORE;
}

static inline enum CallReview call_position(CallWatch *s,Audio54 *a,
    O53Input in,int routing,CallCalibration cal,SleepPosition v,uint32_t now,
    int started,int user_edit,unsigned reduction,unsigned *gain,O53Plan *decision,
    SleepPosition *pair)
{
    int known=call_preference(a,routing);
    *gain=plan54(a,in,reduction,now,decision);
    return call_after_plan(s,a,in,known,cal,v,now,started,user_edit,decision,pair);
}
#endif
