#ifndef I30_CE_AA_UYVY_H
#define I30_CE_AA_UYVY_H

#include "ce_aa_video_frame.h"

#include <stddef.h>
#ifdef I30_PACK_NEON
#include <arm_neon.h>
#endif

/* h264bsd produces tightly packed Y, Cb, Cr planes. Pack U Y0 V Y1 directly
 * into an already locked, top-down surface. Source and destination must not
 * overlap. Pitch and size are in bytes. Leave row padding untouched. */
static inline int i30_pack_uyvy(const I30VideoGeometry *frame, const unsigned char *i420,
                               unsigned char *surface, size_t size, size_t pitch)
{
#ifdef I30_PAIR_UYVY_TRIAL
    if (!frame)
        return 0;
#endif
    const size_t width = frame->width, height = frame->height;
    const size_t coded_w = frame->coded_w, coded_h = frame->coded_h;
    if (!i420 || !surface || !width || !height || !coded_w || !coded_h ||
        ((coded_w | coded_h | frame->left | width) & 1U) ||
        frame->left >= coded_w || width > coded_w - frame->left ||
        frame->top >= coded_h || height > coded_h - frame->top ||
        coded_h > (size_t)-1 / coded_w || width > (size_t)-1 / 2U)
        return 0;
    const size_t luma_size = coded_w * coded_h;
    const size_t row_size = width * 2U;
    if (luma_size > (size_t)-1 - luma_size / 2U || pitch < row_size ||
        size < row_size || height - 1U > (size - row_size) / pitch)
        return 0;

#if defined(I30_PACK_NEON) && defined(I30_PAIR_UYVY_TRIAL)
    /* An even pair of scan lines shares a single U,V row. A partial
     * vector or odd crop must use the original bounded path below. */
    if (!(width & 15U) && !((frame->top | height) & 1U)) {
        for (size_t row = 0; row < height; row += 2U) {
            const size_t source_row = frame->top + row;
            const unsigned char *y = i420 + source_row * coded_w + frame->left;
            const unsigned char *u = i420 + luma_size + source_row / 2U * (coded_w / 2U) + frame->left / 2U;
            const unsigned char *v = u + luma_size / 4U;
            unsigned char *pixel = surface + row * pitch;
            for (size_t x = 0; x < width; x += 16U) {
                const uint8x8x2_t uv = vzip_u8(vld1_u8(u), vld1_u8(v));
                const uint8x16_t chroma = vcombine_u8(uv.val[0], uv.val[1]);
                const uint8x16x2_t first = {{chroma, vld1q_u8(y)}};
                const uint8x16x2_t second = {{chroma, vld1q_u8(y + coded_w)}};
                vst2q_u8(pixel, first);
                vst2q_u8(pixel + pitch, second);
                y += 16;
                u += 8;
                v += 8;
                pixel += 32;
            }
        }
        return 1;
    }
#endif
    for (size_t row = 0; row < height; ++row) {
        const size_t source_row = frame->top + row;
        const unsigned char *y = i420 + source_row * coded_w + frame->left;
        const unsigned char *u = i420 + luma_size + (source_row / 2U) * (coded_w / 2U) + frame->left / 2U;
        const unsigned char *v = u + luma_size / 4U;
        unsigned char *pixel = surface + row * pitch;
        size_t pair = 0;
#ifdef I30_PACK_NEON
        for (; pair + 8U <= width / 2U; pair += 8U) {
            const uint8x8x2_t luma = vld2_u8(y);
            const uint8x8x4_t packed = {{vld1_u8(u), luma.val[0], vld1_u8(v), luma.val[1]}};
            vst4_u8(pixel, packed);
            y += 16;
            u += 8;
            v += 8;
            pixel += 32;
        }
#endif
        for (; pair < width / 2U; ++pair) {
            pixel[0] = *u++;
            pixel[1] = *y++;
            pixel[2] = *v++;
            pixel[3] = *y++;
            pixel += 4;
        }
    }
    return 1;
}

#endif
