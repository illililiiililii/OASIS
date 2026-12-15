/* OASIS isolated scalar AA packer. The caller holds the DD destination
 * lock and has already validated the complete WM_COPYDATA packet. */
#include "ce_aa_uyvy.h"

static int oasis_pack17(const I30VideoGeometry *g, const unsigned char *src,
                        unsigned char *dst, size_t capacity, size_t pitch)
{
    if (!g || !src || !dst)
        return 0;
    if (g->width != 800 || g->height != 480 || g->coded_w != 800 ||
        g->coded_h != 480 || g->left || g->top ||
        (((uintptr_t)src | (uintptr_t)dst | pitch) & 3U))
        return i30_pack_uyvy(g,src,dst,capacity,pitch);
    if (pitch < 1600 || capacity < 1600 || pitch > (capacity - 1600) / 479)
        return 0;
#ifdef OASIS_STRIP19
    /* Four adjacent chroma samples per branch. Use only ARM integer
     * registers, full-word stores into both rows, no reads from DD. */
    const unsigned char *u=src+384000, *v=u+96000;
    for (unsigned row=0; row<480; row+=2) {
        const unsigned char *y=src+row*800, *end=u+400;
        unsigned char *a=dst+row*pitch, *b=a+pitch;
        unsigned uv,tmp,x,z;
        __asm__ volatile (
            "1:\n\t"
            ".set offs19,0\n\t"
            ".rept 4\n\t"
            "ldrb %[uv],[%[u]],#1\n\t"
            "ldrb %[tmp],[%[v]],#1\n\t"
            "ldrb %[x],[%[y],#offs19]\n\t"
            "orr %[uv],%[uv],%[tmp],lsl #16\n\t"
            "ldrb %[z],[%[y],#800+offs19]\n\t"
            "ldrb %[tmp],[%[y],#1+offs19]\n\t"
            "orr %[x],%[uv],%[x],lsl #8\n\t"
            "orr %[z],%[uv],%[z],lsl #8\n\t"
            "orr %[x],%[x],%[tmp],lsl #24\n\t"
            "ldrb %[tmp],[%[y],#801+offs19]\n\t"
            "str %[x],[%[a]],#4\n\t"
            "orr %[z],%[z],%[tmp],lsl #24\n\t"
            "str %[z],[%[b]],#4\n\t"
            ".set offs19,offs19+2\n\t"
            ".endr\n\t"
            "add %[y],%[y],#8\n\t"
            "cmp %[u],%[end]\n\t"
            "bne 1b"
            : [u] "+&r"(u), [v] "+&r"(v), [y] "+&r"(y), [a] "+&r"(a), [b] "+&r"(b),
              [uv] "=&r"(uv), [tmp] "=&r"(tmp), [x] "=&r"(x), [z] "=&r"(z)
            : [end] "r"(end) : "memory","cc");
    }
#elif !defined(OASIS_WORD17)
    /* ARM little endian. Four luma bytes and two of each chroma
     * produce two packed words per line. Never read overlay memory. */
    const unsigned char *u = src + 384000, *v = u + 96000;
    for (unsigned row=0; row<480; row+=2) {
        unsigned char *out = dst + row*pitch;
        const unsigned char *y = src + row*800;
        for (unsigned x=0; x<800; x+=4) {
            uint16_t a,b;
            __builtin_memcpy(&a,u,2);
            __builtin_memcpy(&b,v,2);
            u+=2;
            v+=2;
            uint32_t lo = (a & 255U) | ((b & 255U)<<16);
            uint32_t hi = (a>>8) | ((b & 0xff00U)<<8);
            for (unsigned k=0; k<2; ++k) {
                uint32_t luma;
                __builtin_memcpy(&luma,y+x+k*800,4);
                uint32_t left = lo | ((luma & 255U)<<8) | ((luma & 0xff00U)<<16);
                uint32_t right = hi | ((luma & 0xff0000U)>>8) | (luma & 0xff000000U);
                __builtin_memcpy(out+2*x+k*pitch,&left,4);
                __builtin_memcpy(out+2*x+k*pitch+4,&right,4);
            }
        }
    }
#else
    /* Source is bytes. Store only aligned full words on ARM little endian.
     * may_alias avoids assuming a particular C type for the locked pixels. */
    typedef uint32_t Word __attribute__((__may_alias__));
    const unsigned char *u=src+384000, *v=u+96000;
    for (unsigned row=0; row<480; row+=2) {
        const unsigned char *y=src+row*800;
        Word *a=(Word *)(void *)(dst+row*pitch);
        Word *b=(Word *)(void *)(dst+(row+1)*pitch);
        for (unsigned x=0; x<400; ++x) {
            uint32_t uv=*u++ | ((uint32_t)*v++<<16);
            a[x]=uv | ((uint32_t)y[0]<<8) | ((uint32_t)y[1]<<24);
            b[x]=uv | ((uint32_t)y[800]<<8) | ((uint32_t)y[801]<<24);
            y+=2;
        }
    }
#endif
    return 1;
}
