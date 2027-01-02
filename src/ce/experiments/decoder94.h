/* The scalar PC VID1 model alone may apply the user's preference. A setting
 * cannot substitute for authorization, an owner lease, or a completed fence. */
#if !defined(I30_VID1_STREAM23) || !defined(I30_CE_DSP_VIDEO) || !defined(I30_RUNTIME_ACCELERATION) || \
    defined(I30_DEVICE_BUILD) || defined(OASIS_FUSION58) || defined(OASIS_DEV47) || defined(I30_VIDEO_WORKER)
#error OASIS94 decoder comparison requires the isolated scalar VID1 software model
#endif
typedef CE_HANDLE H;
typedef CE_WCHAR W;
typedef uint32_t U;
#define OASIS_READ_ONLY94
#include "storage94.h"
#undef OASIS_READ_ONLY94

static enum I30Acceleration select_decoder94(enum I30Acceleration allowed)
{
    /* A missing preference is automatic. Explicit software, invalid or
     * interrupted state all prevent a DSP attempt, even on the model. */
    if (allowed != I30_ACCEL_DSP || marker94(0)!=0)
        return I30_ACCEL_SOFTWARE;
    int v=read94();
    if (v<0 || (v&3)==1)
        return I30_ACCEL_SOFTWARE;
    return I30_ACCEL_DSP;
}
