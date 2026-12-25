/* Scalar ARM equivalent of saturating x*128, then adding the 16-bit
 * conversion bias. The upper clip is NOT a multiple of 128. */
#include <stdint.h>
static inline int32_t clip79_sample(int32_t x)
{
#ifdef OASIS_SAT84
#if !defined(__arm__) || defined(__thumb__) || __ARM_ARCH < 7
#error sat84 is an isolated ARMv7 ARM-state candidate
#endif
    /* Clamp to [-2^24, 2^24-1] before shifting, then saturate the
     * positive rounding bias. Saturating the shift alone would wrap.
     * Neither instruction uses a floating point or SIMD register. */
    int32_t out;
    __asm__("ssat %0, #25, %1\n\t"
            "lsl %0, %0, #7\n\t"
            "qadd %0, %0, %2"
            : "=&r"(out) : "r"(x), "r"(0x8000) : "cc");
    return out;
#else
    if (x < INT32_MIN/128) return INT32_MIN+0x8000;
    if (x > (INT32_MAX-0x8000)/128) return INT32_MAX;
    return x*128 + 0x8000;
#endif
}
