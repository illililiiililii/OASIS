/* Local model of a decoded AV-owner observation. No MICOM or CAN I/O.
 * A current owner must have observed a valid illumination report. The default
 * zero of a private LibSystem instance is not a daytime indication. */
#ifndef OASIS_ILLUMINATION98_H
#define OASIS_ILLUMINATION98_H
#if defined(I30_DEVICE_BUILD) || !defined(I30_VIRTUAL_LCD_BENCH) || !defined(OASIS_ILLUMINATION53)
#error This input adapter is for the isolated projection test only
#endif
#include <stdint.h>

typedef struct {
    uint32_t owner;
    uint32_t observed_ms;
    int received;
    int illuminate;
} OasisLamp98;

/* Pass a coherent value from the owner's own event queue. Invalidate on
 * restart, suspend or disconnection. The caller supplies the maximum age
 * only when known. Zero disables the override. Keep sessions below a wrap. */
static inline int oasis_lamp98(OasisLamp98 sample, uint32_t owner,
                               uint32_t now_ms, uint32_t max_age_ms)
{
    if (!owner || sample.owner!=owner || sample.received!=1 ||
        !max_age_ms || max_age_ms>INT32_MAX ||
        now_ms-sample.observed_ms>=max_age_ms ||
        (sample.illuminate!=0 && sample.illuminate!=1))
        return -1;
    return sample.illuminate;
}
#endif
