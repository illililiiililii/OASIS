#ifndef I30_CE_AA_RGB565_H
#define I30_CE_AA_RGB565_H

#include <stddef.h>
#include <stdint.h>

/* WinCE 16-bit BI_BITFIELDS masks: little-endian RGB565 (BGR byte order in memory). */
enum {
    I30_RGB565_RED_MASK = 0xf800U,
    I30_RGB565_GREEN_MASK = 0x07e0U,
    I30_RGB565_BLUE_MASK = 0x001fU
};

/* Same integer coefficients and rounding as h264bsdConvertToBGRA, followed by
 * the standard 5/6/5 truncation. Kept in a host-compilable header so the pixel
 * layout can be unit tested without a Windows CE runtime. */
static inline uint16_t i30_yuv_pixel_rgb565(int c, int d, int e)
{
    int r = (298 * c + 409 * e + 128) >> 8;
    int g = (298 * c - 100 * d - 208 * e + 128) >> 8;
    int b = (298 * c + 516 * d + 128) >> 8;
    r = r < 0 ? 0 : (r > 255 ? 255 : r);
    g = g < 0 ? 0 : (g > 255 ? 255 : g);
    b = b < 0 ? 0 : (b > 255 ? 255 : b);
    return (uint16_t)(((unsigned)r >> 3) << 11 | ((unsigned)g >> 2) << 5 | ((unsigned)b >> 3));
}

/* The chroma products and limited-range offset are constant across a 2x2
 * block. Quantizing before saturation is equivalent for 5/6/5 bits. */
static inline uint16_t i30_rgb565_cell_pixel(int y, int red, int green, int blue)
{
    const int luma = 298 * y;
    int r = (luma + red) >> 11;
    int g = (luma + green) >> 10;
    int b = (luma + blue) >> 11;
    r = r < 0 ? 0 : (r > 31 ? 31 : r);
    g = g < 0 ? 0 : (g > 63 ? 63 : g);
    b = b < 0 ? 0 : (b > 31 ? 31 : b);
    return (uint16_t)((r << 11) | (g << 5) | b);
}

/* Tight planar YUV420 (h264bsd DPB layout), tightly packed top-down RGB565.
 * Both chroma planes are sampled at col/2, row/2. Width and height are even. */
static inline void i30_yuv420_to_rgb565_impl(unsigned width, unsigned height,
                                             const uint8_t *luma, const uint8_t *cb,
                                             const uint8_t *cr, uint16_t *out)
{
    if (!width || !height || ((width | height) & 1U)) return;
    const int bias = 128 - 298 * 16;
    for (unsigned row = 0; row < height; row += 2) {
        const uint8_t *y = luma + (size_t)row * width;
        uint16_t *pixel = out + (size_t)row * width;
        for (unsigned x = 0; x < width; x += 2) {
            const int d = (int)*cb++ - 128, e = (int)*cr++ - 128;
            const int r = bias + 409 * e, g = bias - 100 * d - 208 * e, b = bias + 516 * d;
            pixel[x] = i30_rgb565_cell_pixel(y[x], r, g, b);
            pixel[x + 1] = i30_rgb565_cell_pixel(y[x + 1], r, g, b);
            pixel[x + width] = i30_rgb565_cell_pixel(y[x + width], r, g, b);
            pixel[x + width + 1] = i30_rgb565_cell_pixel(y[x + width + 1], r, g, b);
        }
    }
}

#endif
