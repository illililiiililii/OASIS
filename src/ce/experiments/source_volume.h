/* AV-thread observation only. Never drive the amp or infer a user gesture
 * from LibSound's shared VolumeValue. Store only an explicitly attributed
 * music adjustment followed by a fresh, matching route report. */
#ifndef OASIS_SOURCE_VOLUME_H
#define OASIS_SOURCE_VOLUME_H
#include "audio54.h"
#include "../gd13my_home_radio.h"

typedef struct {
    uint32_t owner, context, when, window;
    uint8_t expected, waiting, valid, value[2];
} SourceVolume;

typedef struct {
    O53Input in;
    uint32_t sample, controls;
    uint8_t guidance, muted, limit; /* confirmed music range, zero if unknown */
} SourceView;

static inline unsigned volume_source(const Audio54 *a,SourceView v)
{
    if (!a->epoch || v.in.owner!=a->epoch || a->pending ||
        v.in.power!=1 || v.in.route_known!=1 || v.in.safe_music!=1 ||
        v.in.warning || v.in.call || v.in.reverse || v.guidance || v.muted ||
        !v.limit || (v.controls & (HOME_AV_STATUS_MASK|HOME_AV_MUTED)) !=
        (HOME_AV_MEDIA_READY|HOME_AV_PLAYING)) return AV54_ROUTES;
    /* gd13my_home_av publishes the band/frequency and presets for radio
     * only. CAN_MUTE is a radio/DMB capability. A BT generation must not
     * be attached to a USB observation, even if playback bits look valid. */
    if (v.sample || (v.controls & (HOME_AV_PRESET_MASK|HOME_AV_CAN_MUTE)))
        return AV54_ROUTES;
    switch(v.controls & HOME_AV_SOURCE_MASK) {
    case HOME_AV_USB: if (!v.in.bt && !(v.controls>>22)) return AV54_GENERAL; break;
    case HOME_AV_BT: if (v.in.bt==1 && (v.controls>>22)) return AV54_BT; break;
    }
    return AV54_ROUTES;
}

/* Every source boundary or loss of priority cancels the outstanding proof.
 * Saved values are volatile, never backed up or sent to a device. */
static inline void volume_review(SourceVolume *s,const Audio54 *a,SourceView v,uint32_t now)
{
    if (v.in.power!=1) { *s=(SourceVolume){0}; return; }
    if (s->waiting && (v.in.user_volume || volume_source(a,v)>=AV54_NAV ||
        s->owner!=a->epoch || s->context!=home_source_context(v.sample,v.controls) ||
        now-s->when>=s->window || s->expected>v.limit)) s->waiting=0;
}

static inline int volume_adjusted(SourceVolume *s,const Audio54 *a,SourceView v,
                                  unsigned target,uint32_t now,uint32_t window)
{
    volume_review(s,a,v,now);
    s->waiting=0;
    if (v.in.user_volume!=1 || volume_source(a,v)>=AV54_NAV ||
        target>v.limit || !window || window>=0x80000000U) return 0;
    s->owner=a->epoch;
    s->context=home_source_context(v.sample,v.controls);
    s->when=now;
    s->window=window;
    s->expected=(uint8_t)target;
    s->waiting=1;
    return 1;
}

static inline int volume_received(SourceVolume *s,Audio54 *a,SourceView v,uint32_t epoch,
                                  unsigned kind,uint8_t value,uint32_t stamp)
{
    /* Review live priority and source changes even on a late reply.
     * A previous owner cannot supply elapsed time for this owner's
     * gesture. The next local event still checks the original deadline. */
    if (epoch!=a->epoch || !epoch) {
        volume_review(s,a,v,s->when);
        return 0;
    }
    /* Within one owner, the receiver may deliver a pre-gesture sample
     * late. Keep the independent route history in order, but never use
     * that sample to expire or confirm the gesture. An exactly half-range
     * timestamp is ambiguous and still cancels via the normal review. */
    if (s->waiting && stamp-s->when>0x80000000U) {
        volume_review(s,a,v,s->when);
        report54(a,epoch,kind,value,stamp);
        return 0;
    }
    volume_review(s,a,v,stamp);
    unsigned route=volume_source(a,v);
    unsigned status=report54(a,epoch,kind,value,stamp);
    if (!s->waiting || epoch!=s->owner || status==IGNORED54) return 0;
    s->waiting=0;
    if (status!=OBSERVED54 || stamp==s->when || value!=s->expected ||
        route>=AV54_NAV || kind!=(route==AV54_BT ? 0x38U : 0xd6U)) return 0;
    s->value[route]=value;
    s->valid|=(uint8_t)(1U<<route);
    return 1;
}

static inline int volume_remembered(const SourceVolume *s,const Audio54 *a,SourceView v)
{
    unsigned route=volume_source(a,v);
    if (route>=AV54_NAV || s->waiting || v.in.user_volume ||
        !(s->valid&(1U<<route)) || s->value[route]>v.limit) return -1;
    return s->value[route];
}
#endif
