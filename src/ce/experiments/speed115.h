/* Feature 28. Only a validated speed from the current GNSS owner is
 * eligible. No conversion from B16 pulses, map movement or AVC level. */
#ifndef OASIS_SPEED115_H
#define OASIS_SPEED115_H
#include <stdint.h>
enum { UNKNOWN115, GNSS115, PULSE115, FUSED115, AVC115 };
typedef struct {
    uint32_t owner, observed_ms;
    int source, fix_valid, speed_valid, kmh;
} Speed115;

/* Caller validates units and range for its receiver, invalidates the owner
 * on suspend or restart, and provides the measured expiry interval. */
static inline int speed115(Speed115 sample,uint32_t owner,uint32_t now,
                           uint32_t expiry,int verified_limit)
{
    if(!owner || sample.owner!=owner || sample.source!=GNSS115 ||
       sample.fix_valid!=1 || sample.speed_valid!=1 || sample.kmh<0 ||
       verified_limit<=0 || sample.kmh>verified_limit || !expiry ||
       expiry>INT32_MAX || now-sample.observed_ms>=expiry)return 0;
    return sample.kmh;
}
#endif
