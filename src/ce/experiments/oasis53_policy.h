/* Pure decision probe. No WinCE calls, writes, device ownership or actuator outputs. */
#ifndef OASIS53_POLICY_H
#define OASIS53_POLICY_H
#include <stdint.h>

enum O53Key { O53_STOCK, O53_REQUEST_AA, O53_REQUEST_MAP, O53_BLOCKED };
enum O53Music { O53_KEEP, O53_DUCK, O53_SILENCE };
enum O53Direction { O53_NORMAL, O53_SLEEP, O53_DRIVER };
typedef struct {
    uint32_t session, picture_session;
    uint8_t active, aa_foreground, stock_priority, pending;
} O53Screen;

static inline unsigned o53_navi(const O53Screen *s, uint32_t observed)
{
    if (s->stock_priority || s->pending || s->session != observed)
        return O53_BLOCKED;
    if (!s->session || !s->active)
        return O53_STOCK;
    if (s->aa_foreground)
        return O53_REQUEST_MAP;
    return s->picture_session == s->session ? O53_REQUEST_AA : O53_STOCK;
}

/* This is a media-only overlay, never a global volume or mute setting.
 * The actual baseline remains the live owner value. No old volume is replayed. */
typedef struct {
    uint32_t owner;
    uint8_t reverse, overridden, sleep, call, privacy_intent;
} O53Audio;
typedef struct {
    uint32_t owner;
    uint8_t power, reverse, user_volume, call, bt, route_known;
    uint8_t sleep_on, sleep_off, safe_music, safe_sleep, safe_driver;
    uint8_t warning, preference;
} O53Input;
typedef struct {
    uint8_t music, direction;
} O53Plan;

static inline O53Plan o53_review(O53Audio *a, O53Input i)
{
    O53Plan p = { O53_KEEP, O53_NORMAL };
    if (i.power != 1) {
        uint8_t remembered = a->privacy_intent;
        *a = (O53Audio){0};
        a->privacy_intent = remembered;
        return p;
    }
    if (i.sleep_on) a->sleep = 1;
    if (i.sleep_off) a->sleep = 0;
    /* A new source or unknown knob target cancels the previous overlay. */
    if (!i.reverse || !a->reverse) a->overridden = 0;
    if (i.reverse && (i.user_volume || (a->reverse && a->owner != i.owner)))
        a->overridden = 1;
    a->reverse = i.reverse;
    a->owner = i.owner;
    a->call = i.call == 1 && i.bt == 1;
    if (!i.owner || i.route_known != 1 || i.warning) return p;
    if (i.call) {
        if (a->call && a->privacy_intent && i.safe_driver == 1 && !i.reverse)
            p.direction = O53_DRIVER;
        return p;
    }
    if (i.reverse) {
        if (i.reverse == 1 && !a->overridden && i.safe_music == 1 && i.preference <= O53_SILENCE)
            p.music = i.preference;
    } else if (a->sleep && i.safe_sleep == 1) {
        p.direction = O53_SLEEP;
    }
    return p;
}
#endif
