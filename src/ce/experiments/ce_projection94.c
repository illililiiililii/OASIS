/* Separate PC translation unit. Never alter the receiver's reviewed sources
 * or its selection on the physical target. Preserve the existing capability
 * check and further restrict DSP use by the read-only user preference. */
#include "../ce_aa_video.h"
#include "decoder94.h"
static enum I30Acceleration preferred94(void)
{
    return select_decoder94(i30_acceleration_preference());
}
#define i30_acceleration_preference preferred94
#include "../ce_aa_projection.c"
#undef i30_acceleration_preference
