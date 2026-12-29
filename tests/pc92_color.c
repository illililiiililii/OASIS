/* Win64-only color model. No guest addresses. The caller has already
 * assembled a complete 800x480 I420 image in ordinary host memory. */
#if !defined(_M_X64) || defined(I30_DEVICE_BUILD)
#error PC x64 test only
#endif
#include <emmintrin.h>
#include <stdint.h>
#include <string.h>

static __forceinline __m128i chroma(const uint8_t *src)
{
    int bits;
    memcpy(&bits,src,sizeof(bits));
    __m128i c=_mm_unpacklo_epi8(_mm_cvtsi32_si128(bits),_mm_setzero_si128());
    c=_mm_sub_epi16(c,_mm_set1_epi16(128));
    return _mm_unpacklo_epi16(c,c);
}

static __forceinline __m128i component(__m128i y,__m128i c,short factor)
{
    const __m128i mul=_mm_set_epi16(factor,298,factor,298,factor,298,factor,298);
    const __m128i bias=_mm_set1_epi32(128);
    const __m128i a=_mm_madd_epi16(_mm_unpacklo_epi16(y,c),mul);
    const __m128i b=_mm_madd_epi16(_mm_unpackhi_epi16(y,c),mul);
    return _mm_packs_epi32(_mm_srai_epi32(_mm_add_epi32(a,bias),8),
                           _mm_srai_epi32(_mm_add_epi32(b,bias),8));
}

static __forceinline void line(const uint8_t *src,uint8_t *out,__m128i u,__m128i v,
                               __m128i green_a,__m128i green_b)
{
    const __m128i yy=_mm_loadl_epi64((const __m128i *)src);
    const __m128i y=_mm_sub_epi16(_mm_unpacklo_epi8(yy,_mm_setzero_si128()),_mm_set1_epi16(16));
    const __m128i b=component(y,u,516);
    const __m128i r=component(y,v,409);
    const __m128i mul=_mm_set1_epi32(298);
    const __m128i ya=_mm_madd_epi16(_mm_unpacklo_epi16(y,_mm_setzero_si128()),mul);
    const __m128i yb=_mm_madd_epi16(_mm_unpackhi_epi16(y,_mm_setzero_si128()),mul);
    const __m128i g=_mm_packs_epi32(_mm_srai_epi32(_mm_add_epi32(ya,green_a),8),
                                    _mm_srai_epi32(_mm_add_epi32(yb,green_b),8));
    const __m128i bg=_mm_unpacklo_epi8(_mm_packus_epi16(b,b),_mm_packus_epi16(g,g));
    const __m128i ra=_mm_unpacklo_epi8(_mm_packus_epi16(r,r),_mm_set1_epi8(-1));
    _mm_storeu_si128((__m128i *)out,_mm_unpacklo_epi16(bg,ra));
    _mm_storeu_si128((__m128i *)(out+16),_mm_unpackhi_epi16(bg,ra));
}

__declspec(dllexport) int oasis_color92(const uint8_t *src,uint32_t bytes,uint8_t *dst,uint32_t size)
{
    if (!src || !dst || bytes!=576000 || size!=1536000)
        return 0;
    const uintptr_t a=(uintptr_t)src, b=(uintptr_t)dst;
    if ((a<=b && b-a<bytes) || (b<a && a-b<size))
        return 0;
    const __m128i bias=_mm_set1_epi32(128);
    const __m128i mul=_mm_set_epi16(-208,-100,-208,-100,-208,-100,-208,-100);
    for (unsigned row=0;row<480;row+=2) {
        for (unsigned x=0;x<800;x+=8) {
            const unsigned i=row*800+x, j=row*200+x/2;
            const __m128i u=chroma(src+384000+j);
            const __m128i v=chroma(src+480000+j);
            const __m128i g0=_mm_add_epi32(bias,_mm_madd_epi16(_mm_unpacklo_epi16(u,v),mul));
            const __m128i g1=_mm_add_epi32(bias,_mm_madd_epi16(_mm_unpackhi_epi16(u,v),mul));
            line(src+i,dst+i*4,u,v,g0,g1);
            line(src+i+800,dst+(i+800)*4,u,v,g0,g1);
        }
    }
    return 1;
}
