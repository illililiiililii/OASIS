/* Experimental PC scanout helper. No emulator or guest state is modified. */
#include <stdint.h>
#include <stddef.h>
#ifdef _WIN32
#define EXPORT __declspec(dllexport)
#else
#define EXPORT __attribute__((visibility("default")))
#endif

/* Inputs have already passed layout validation. Sizes are rechecked here. */
EXPORT int oasis_rgb565_key(const uint8_t *front, size_t front_len, size_t front_stride,
                            const uint8_t *back, size_t back_len, size_t back_stride,
                            size_t width, size_t height, uint16_t key,
                            uint8_t *out, size_t out_len)
{
    size_t rowbytes, y, x;
    if (!front || !back || !out || !width || !height || width > 2048 || height > 2048)
        return 0;
    rowbytes = width * 2;
    if (front_stride < rowbytes || back_stride < rowbytes ||
        (height - 1) > (SIZE_MAX - rowbytes) / front_stride ||
        (height - 1) > (SIZE_MAX - rowbytes) / back_stride ||
        front_len < (height - 1) * front_stride + rowbytes ||
        back_len < (height - 1) * back_stride + rowbytes ||
        out_len < height * rowbytes)
        return 0;
    for (y = 0; y < height; ++y) {
        const uint8_t *f = front + y * front_stride;
        const uint8_t *b = back + y * back_stride;
        uint8_t *d = out + y * rowbytes;
        for (x = 0; x < rowbytes; x += 2) {
            const uint8_t *source = (f[x] == (uint8_t)key && f[x + 1] == (uint8_t)(key >> 8)) ? b : f;
            d[x] = source[x];
            d[x + 1] = source[x + 1];
        }
    }
    return 1;
}
