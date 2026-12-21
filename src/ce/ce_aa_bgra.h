#ifndef I30_CE_AA_BGRA_H
#define I30_CE_AA_BGRA_H

#include <stdint.h>

/* With 8-bit Y,Cb,Cr the unclipped components are in [-277,534].
 * Fold the lower clamp into the zero-filled prefix. */
static inline unsigned i30_clip_bgra(int value)
{
#define I30_RAMP(n) n, n+1, n+2, n+3, n+4, n+5, n+6, n+7, n+8, n+9, n+10, n+11, n+12, n+13, n+14, n+15
    static const uint8_t clip[288 + 544] = {
        [288] = I30_RAMP(0), I30_RAMP(16), I30_RAMP(32), I30_RAMP(48),
        I30_RAMP(64), I30_RAMP(80), I30_RAMP(96), I30_RAMP(112),
        I30_RAMP(128), I30_RAMP(144), I30_RAMP(160), I30_RAMP(176),
        I30_RAMP(192), I30_RAMP(208), I30_RAMP(224), I30_RAMP(240),
        [288 + 256 ... 288 + 543] = 255
    };
#undef I30_RAMP
    return clip[(unsigned)value >> 8];
}

static inline unsigned i30_bgra_pixel(unsigned y, int b, int g, int r)
{
    const int luma = 298 * (int)y;
    return 0xff000000U | i30_clip_bgra(luma + b) |
           (i30_clip_bgra(luma + g) << 8) | (i30_clip_bgra(luma + r) << 16);
}

/* The decoder exposes tightly packed I420 with macroblock-aligned coded
 * dimensions. One chroma sample is shared by a 2x2 square, even on cropped
 * streams. The caller crops the result only when blitting. */
#ifdef OASIS_DEV48
__attribute__((noinline, optimize("O2")))
static void i30_bgra_planes(unsigned width, unsigned height, const uint8_t *data,
                            const uint8_t *u, const uint8_t *v, const unsigned stride[3],
                            unsigned *out)
{
    const unsigned pitch = stride[0];
#else
__attribute__((noinline, optimize("O2")))
void i30_bgra_blocks(unsigned width, unsigned height, const uint8_t *data, unsigned *out)
{
    const unsigned pixels = width * height;
    const uint8_t *u = data + pixels, *v = u + pixels / 4;
    const unsigned pitch = width;
#endif
    const int bias = 288 * 256 + 128 - 298 * 16;
    for (unsigned row = 0; row < height; row += 2) {
        for (unsigned x = 0; x < width; x += 2) {
            const int d = (int)*u++ - 128, e = (int)*v++ - 128;
            const int b = bias + 516 * d, g = bias - 100 * d - 208 * e, r = bias + 409 * e;
#ifdef I30_BGRA_FLAT_TRIAL
            /* A constant-luma 2x2 I420 cell has a single exact output color. */
            if (data[x] == data[x+1] && data[x] == data[x+pitch] && data[x] == data[x+pitch+1]) {
                unsigned pixel = i30_bgra_pixel(data[x], b, g, r);
                out[x] = out[x+1] = out[x+width] = out[x+width+1] = pixel;
                continue;
            }
#endif
            out[x] = i30_bgra_pixel(data[x], b, g, r);
            out[x + 1] = i30_bgra_pixel(data[x + 1], b, g, r);
            out[x + width] = i30_bgra_pixel(data[x + pitch], b, g, r);
            out[x + width + 1] = i30_bgra_pixel(data[x + pitch + 1], b, g, r);
        }
#ifdef OASIS_DEV48
        if (row + 2 == height) break;
        u += stride[1] - width / 2;
        v += stride[2] - width / 2;
#endif
        data += pitch * 2;
        out += width * 2;
    }
}

#ifdef OASIS_DEV48
__attribute__((noinline))
void i30_bgra_blocks(unsigned w, unsigned h, const uint8_t *p, unsigned *out)
{
    const unsigned stride[3] = {w, w/2, w/2};
    const unsigned n = w*h;
    i30_bgra_planes(w, h, p, p+n, p+n+n/4, stride, out);
}
#endif

#endif
