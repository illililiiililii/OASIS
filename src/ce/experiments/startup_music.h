/* One ACC edge, one isolated media stream. No system mute, registry,
 * MICOM or amplifier access. Percent is a digital gain ceiling only.
 * The caller owns one zero-initialized state across reconnects and
 * supplies a monotonic, nonzero ACC generation, not the AA session ID. */
#ifndef OASIS_STARTUP_MUSIC_H
#define OASIS_STARTUP_MUSIC_H
#include "audio54.h"

typedef struct {
    uint32_t ignition, owner;
    uint8_t armed, ceiling;
} StartupMusic;

static inline int startup_arm(StartupMusic *s,uint32_t ignition,unsigned confirmed_edge,
                              unsigned before_media,unsigned ceiling)
{
    if (!ignition || (s->ignition && (ignition==s->ignition ||
            ignition-s->ignition>=0x80000000U))) return 0;
    *s=(StartupMusic){.ignition=ignition};
    if (confirmed_edge!=1 || before_media!=1 || ceiling>100) return 0;
    s->armed=1;
    s->ceiling=(uint8_t)ceiling;
    return 1;
}

/* Review every ownership boundary and every attempt, including retries.
 * Guidance-only work must not bind the next music owner's identity.
 * A loss of proof or deliberate volume change retires this ACC choice. */
static inline unsigned startup_gain(StartupMusic *s,uint32_t ignition,O53Input in,
                                    unsigned media,unsigned existing)
{
    if (!s->armed) return existing;
    if (ignition!=s->ignition || in.power!=1 || in.user_volume ||
        (s->owner && s->owner!=in.owner) || media>1 || existing>100 ||
        /* Before the first music block a guide has no music owner.
         * Once bound, losing that owner's permission during a guide is
         * still a source boundary, even if music later reports the same ID. */
        ((media || s->owner) && (!in.owner || in.safe_music!=1 || in.route_known!=1 || in.bt))) {
        s->armed=0;
        return existing;
    }
    if (!media) return existing;
    s->owner=in.owner;
    return existing<s->ceiling ? existing : s->ceiling;
}
#endif
