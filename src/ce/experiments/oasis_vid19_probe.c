/* OASIS .061 passive diagnostic for a private, immutable UYVY snapshot.
 * This never accepts a physical address or releases a driver buffer.
 * A zero result describes pixels only, not DMA completion or DSP execution. */
#include <stdint.h>
#include <stddef.h>

static unsigned component(unsigned tag, unsigned n, unsigned base)
{
    return base + ((tag + n) & 63U);
}

/* Index 0 is a new IDR. 1..59 are interdependent P pictures. */
int oasis_vid19_pixels(const uint8_t *p, size_t size, size_t stride,
                       unsigned tag, unsigned frame)
{
    if (!p || tag > 63 || frame > 59 || stride < 1600 || stride > 16384 ||
        size < stride * 479 + 1600)
        return -1;
    /* Each macroblock number has one possible writer in this GOP. */
    unsigned char ids[1500] = {0};
    for (unsigned n = 1; n <= frame; ++n)
        ids[(n * 101) % 1499] = (unsigned char)n;
    for (unsigned mb = 0; mb < 1500; ++mb) {
        unsigned n = ids[mb];
        unsigned y = 128, u = 128, v = 128;
        if (n || mb == 1499) {
            y = component(tag,n,32);
            u = component(tag,n,64);
            v = component(tag,n,160);
        }
        const uint8_t *block = p + (mb/50)*16*stride + (mb%50)*32;
        for (unsigned row = 0; row < 16; ++row) {
            const uint8_t *line = block + row*stride;
            for (unsigned x = 0; x < 32; x += 4)
                if (line[x] != u || line[x+1] != y || line[x+2] != v || line[x+3] != y)
                    return (int)mb+1;
        }
    }
    return 0;
}
