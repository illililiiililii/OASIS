/* ARMv7 NEON trial only. Caller owns three stable, readable, top-down
 * 4:2:0 planes and an independent, already locked UYVY surface.
 * No addresses are shared with the driver after the caller unlocks. */
#ifndef I30_CE_UYVY_PLANES_H
#define I30_CE_UYVY_PLANES_H
#include <arm_neon.h>
#include <stddef.h>
#include <stdint.h>

static inline int i30_pack_planes(const uint8_t *const planes[3], const int strides[3],
                                  unsigned width, unsigned height, uint8_t *dst,
                                  size_t capacity, size_t pitch)
{
    if (!planes || !strides || !dst || !width || !height || width > 800 || height > 480 ||
        (width & 15U) || (height & 1U) || pitch < width * 2U || capacity < width * 2U ||
        height - 1U > (capacity - width * 2U) / pitch ||
        capacity - 1U > UINTPTR_MAX - (uintptr_t)dst)
        return 0;
    for (unsigned i = 0; i < 3; ++i) {
        unsigned w = i ? width / 2U : width, h = i ? height / 2U : height;
        if (!planes[i] || strides[i] < (int)w ||
            UINTPTR_MAX - (uintptr_t)planes[i] < w - 1U ||
            h - 1U > (UINTPTR_MAX - (uintptr_t)planes[i] - (w - 1U)) / (unsigned)strides[i])
            return 0;
    }
    for (unsigned row = 0; row < height; row += 2U) {
        const uint8_t *y = planes[0] + row * strides[0];
        const uint8_t *u = planes[1] + (row / 2U) * strides[1];
        const uint8_t *v = planes[2] + (row / 2U) * strides[2];
        uint8_t *line = dst + row * pitch;
        for (unsigned x = 0; x < width; x += 16U) {
            uint8x8x2_t uv = vzip_u8(vld1_u8(u + x / 2U), vld1_u8(v + x / 2U));
            uint8x16_t c = vcombine_u8(uv.val[0], uv.val[1]);
            uint8x16x2_t first = {{c, vld1q_u8(y + x)}};
            uint8x16x2_t next = {{c, vld1q_u8(y + strides[0] + x)}};
            vst2q_u8(line + x * 2U, first);
            vst2q_u8(line + pitch + x * 2U, next);
        }
    }
    return 1;
}
#endif
