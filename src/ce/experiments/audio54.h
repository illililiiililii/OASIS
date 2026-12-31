/* Per-owner reports. Caller serializes on the AV thread. No actuator calls. */
#ifndef OASIS_AUDIO54_H
#define OASIS_AUDIO54_H
#include "oasis53_policy.h"
enum { AV54_GENERAL, AV54_BT, AV54_NAV, AV54_ROUTES };
typedef struct {
    uint32_t stamp;
    uint8_t valid, value;
} Volume54;
typedef struct {
    Volume54 observed[AV54_ROUTES];
    O53Audio state;
    uint32_t epoch, sent, window;
    uint8_t pending, target, expected;
} Audio54;

static inline void begin54(Audio54 *a, uint32_t epoch)
{
    /* A new source invalidates all observations, even when the same
       telephone reconnects. Preserve the ACC-scoped sleep preference. */
    for (unsigned i=0; i<AV54_ROUTES; ++i) a->observed[i].valid=0;
    a->epoch=epoch;
    a->pending=0;
    if (a->state.reverse) a->state.overridden=1;
}

static inline int expect54(Audio54 *a, unsigned route, uint8_t value,
                           uint32_t now, uint32_t window)
{
    if (!a->epoch || route>=AV54_ROUTES || !window || window>=0x80000000U ||
        (a->pending && now-a->sent< a->window)) return 0;
    a->target=(uint8_t)route;
    a->expected=value;
    a->sent=now;
    a->window=window;
    a->pending=1;
    return 1;
}

enum { IGNORED54, OBSERVED54, CONSISTENT54, CHANGED54 };
/* A matching report is consistent with a request. It does not identify
   its sender or prove actual output. Never infer a knob event here. */
static inline unsigned report54(Audio54 *a, uint32_t epoch, unsigned kind,
                                uint8_t value, uint32_t stamp)
{
    if (!epoch || a->epoch!=epoch) return IGNORED54;
    unsigned r;
    switch(kind) {
        case 0xd6: r=AV54_GENERAL; break;
        case 0x38: r=AV54_BT; break;
        case 0xd1: r=AV54_NAV; break;
        default: return IGNORED54;
    }
    Volume54 *v=&a->observed[r];
    if (v->valid && stamp-v->stamp>=0x80000000U) return IGNORED54;
    *v=(Volume54){stamp,1,value};
    uint32_t age=stamp-a->sent;
    if (!a->pending || age>=0x80000000U) return OBSERVED54;
    if (age>=a->window) a->pending=0;
    if (!a->pending || r!=a->target || !age) return OBSERVED54;
    a->pending=0;
    return value==a->expected ? CONSISTENT54 : CHANGED54;
}

/* Return a local media gain in percent. Never apply to mixed audio,
   guidance, HFP, warnings or the amplifier. Hardware permissions default off. */
static inline unsigned plan54(Audio54 *a,O53Input in,unsigned reduction,
                              uint32_t now,O53Plan *out)
{
    if (a->epoch!=in.owner || in.power!=1) begin54(a,in.power==1 ? in.owner : 0);
    if (in.user_volume || in.warning || in.route_known!=1 || now-a->sent>=a->window)
        a->pending=0;
    if (reduction>100) in.preference=O53_KEEP;
    *out=o53_review(&a->state,in);
    return out->music==O53_SILENCE ? 0 : out->music==O53_DUCK ? 100-reduction : 100;
}
#endif
