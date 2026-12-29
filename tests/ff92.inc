/* PC-only comparison. Copy into the worker's private snapshot, synchronously.
 * Check all ranges, including the descriptor, before the first write. */
#if !defined(OASIS_PLANE89) || defined(I30_DEVICE_BUILD) || !defined(__arm__)
#error isolated PC planar trial only
#endif
static __attribute__((noinline)) int ff10_copy(uint8_t *dst,const unsigned *p)
{
    const uintptr_t d=(uintptr_t)dst, m=(uintptr_t)p;
    if (!dst || !p || (m&3) || d>UINT32_MAX-576000U || m>UINT32_MAX-32U ||
        (d<m+32 && m<d+576000U) || p[0]!=800 || p[1]!=480)
        return 0;
    for (unsigned i=0; i<3; ++i) {
        const unsigned w=i?400:800, h=i?240:480;
        const unsigned s=p[2+i], pitch=p[5+i];
        if (!s || pitch<w || pitch>4096 || s>UINT32_MAX-h*pitch ||
            (s<d+576000U && d<s+(h-1)*pitch+w))
            return 0;
    }
    for (unsigned i=0; i<3; ++i) {
        unsigned bytes=i?400:800, rows=i?240:480;
        const unsigned pitch=p[5+i];
        const uint8_t *src=(const uint8_t *)(uintptr_t)p[2+i];
        if (pitch==bytes) {
            bytes*=rows;
            rows=1;
        }
        for (unsigned y=0; y<rows; ++y,dst+=bytes)
            __builtin_memcpy(dst,src+y*pitch,bytes);
    }
    return 1;
}
