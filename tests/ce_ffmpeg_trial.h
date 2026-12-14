/* Only for a co-mapped ARM ELF in Unicorn. Never include in device builds. */
#if !defined(I30_UNICORN_ELF) || defined(I30_DEVICE_BUILD)
#error Unsupported FFmpeg ABI
#endif
typedef struct {
    unsigned magic;
    int (*open)(void);
    int (*step)(uint8_t *, int, unsigned *);
    int (*pack)(uint8_t *, unsigned, unsigned);
    unsigned (*heap)(void);
    unsigned (*close)(void);
    unsigned peak, remaining, decoded, packed, owner, input_bytes;
#ifdef I30_FF_PLANAR
    const unsigned *planes;
#endif
} Trial;
#define FF ((volatile Trial *)0x02f00000u)
static inline int pack_current(uint8_t *dst, unsigned size, unsigned pitch)
{
#ifdef I30_FF_PLANAR
    const unsigned *src = FF->planes;
    if (!FF->owner || !src || size != 576000 || pitch != 1600)
        return 0;
    for (unsigned i=0; i<3; ++i) {
        unsigned w = i ? 400 : 800, h = i ? 240 : 480;
        if (src[5+i] < w || src[5+i] > 4096)
            return 0;
        for (unsigned y=0; y<h; ++y, dst+=w)
            __builtin_memcpy(dst, (void *)(uintptr_t)(src[2+i]+y*src[5+i]), w);
    }
    return 1;
#else
    if (!FF->owner || !FF->pack(dst, size, pitch))
        return 0;
    FF->packed++;
    return 1;
#endif
}
