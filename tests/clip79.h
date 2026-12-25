/* Scalar ARM equivalent of saturating x*128, then adding the 16-bit
 * conversion bias. The upper clip is NOT a multiple of 128. */
#include <stdint.h>
static inline int32_t clip79_sample(int32_t x)
{
    if (x < INT32_MIN/128) return INT32_MIN+0x8000;
    if (x > (INT32_MAX-0x8000)/128) return INT32_MAX;
    return x*128 + 0x8000;
}
