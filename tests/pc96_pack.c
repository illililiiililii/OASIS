/* Win64 PC model only. Host-owned contiguous images, synchronous transfer. */
#if !defined(_M_X64) || defined(I30_DEVICE_BUILD)
#error Win64 PC model only
#endif
#include <stdint.h>
#include <emmintrin.h>

static __forceinline void paired(const uint8_t *luma, __m128i uv, uint8_t *dst)
{
    const __m128i y=_mm_loadu_si128((const __m128i *)luma);
    _mm_storeu_si128((__m128i *)dst, _mm_unpacklo_epi8(uv,y));
    _mm_storeu_si128((__m128i *)(dst+16), _mm_unpackhi_epi8(uv,y));
}

__declspec(dllexport) int oasis_pack96(const uint8_t *in,uint32_t len,uint8_t *out,uint32_t size)
{
    if (!in || !out || len!=576000 || size!=768000) return 0;
    const uintptr_t a=(uintptr_t)in,b=(uintptr_t)out;
    if (a>UINTPTR_MAX-len || b>UINTPTR_MAX-size || (a<b+size && b<a+len)) return 0;
    for (unsigned row=0;row<240;row++) {
        for (unsigned col=0;col<400;col+=16) {
            const unsigned c=row*400+col;
            const __m128i u=_mm_loadu_si128((const __m128i *)(in+384000+c));
            const __m128i v=_mm_loadu_si128((const __m128i *)(in+480000+c));
            const __m128i lo=_mm_unpacklo_epi8(u,v),hi=_mm_unpackhi_epi8(u,v);
            const unsigned pos=row*1600+col*2;
            paired(in+pos,lo,out+2*pos);
            paired(in+pos+16,hi,out+2*pos+32);
            paired(in+pos+800,lo,out+2*pos+1600);
            paired(in+pos+816,hi,out+2*pos+1632);
        }
    }
    return 1;
}
