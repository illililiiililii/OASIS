/* C64x+ producer-side post-decode conversion. No device binding or submission.
 * Input is an exclusively held, coherent, tightly packed I420 frame. The
 * caller must validate the two DDR mappings and keep them disjoint and
 * stable through completion. No decoder reference or EDMA release implied. */
#ifndef OASIS_I420_BAND_H
#define OASIS_I420_BAND_H
#include "oasis_uyvy_publish.h"

#if defined(_TMS320C6X)
#if !defined(_TMS320C6400_PLUS) || !defined(_LITTLE_ENDIAN) || defined(OASIS_PACK96_REFERENCE)
#error Requires the little-endian C64x+ intrinsic implementation
#endif
#include <c6x.h>
static inline uint32_t oasis_lo96(uint32_t x) { return _unpklu4(x); }
static inline uint32_t oasis_hi96(uint32_t x) { return _unpkhu4(x); }
static inline uint32_t oasis_read96(const uint8_t *p) { return _amem4_const(p); }
static inline void oasis_write96(uint8_t *p, uint32_t low, uint32_t high)
{
    _amem8(p)=_itoll(high,low);
}
#elif defined(OASIS_PACK96_REFERENCE) && defined(OASIS_PUBLISH_COMPILE_ONLY)
/* Portable instruction semantics for a private test, never a DSP fallback. */
static inline uint32_t oasis_lo96(uint32_t x) { return (x&255u)|((x&65280u)<<8); }
static inline uint32_t oasis_hi96(uint32_t x) { return oasis_lo96(x>>16); }
static inline uint32_t oasis_read96(const uint8_t *p)
{
    return p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);
}
static inline void oasis_write96(uint8_t *p, uint32_t low, uint32_t high)
{
    for (unsigned i=0;i<4;++i) {
        p[i]=(uint8_t)(low>>(8*i));
        p[i+4]=(uint8_t)(high>>(8*i));
    }
}
#else
#error This producer is only for a C64x+ build or the isolated instruction test
#endif

enum { OASIS_Y96=800*480, OASIS_I42096=OASIS_Y96*3/2 };

static inline void oasis_pixels96(uint8_t *d, uint32_t y, uint32_t uv)
{
    oasis_write96(d,oasis_lo96(uv)|(oasis_lo96(y)<<8),
                     oasis_hi96(uv)|(oasis_hi96(y)<<8));
}

/* Two luma rows share four U and four V samples per eight columns.
 * No intermediate NV12 or RGB allocation. The destination begins on
 * a cache-line boundary and is written in aligned double words. */
static inline void oasis_rows96(const uint8_t *restrict y, const uint8_t *restrict u,
                                 const uint8_t *restrict v, uint8_t *restrict d)
{
    for (unsigned x=0;x<800;x+=8) {
        uint32_t a=oasis_read96(u+x/2), b=oasis_read96(v+x/2);
        uint32_t uv0=oasis_lo96(a)|(oasis_lo96(b)<<8);
        uint32_t uv1=oasis_hi96(a)|(oasis_hi96(b)<<8);
        oasis_pixels96(d+x*2,     oasis_read96(y+x),    uv0);
        oasis_pixels96(d+x*2+8,   oasis_read96(y+x+4),  uv1);
        oasis_pixels96(d+x*2+1600,oasis_read96(y+x+800),uv0);
        oasis_pixels96(d+x*2+1608,oasis_read96(y+x+804),uv1);
    }
}

static inline int oasis_frame96(uint32_t src,uint32_t n,uint32_t dst,uint32_t capacity)
{
    uint32_t addr,bytes;
    return src && !(src&3u) && n==OASIS_I42096 && src<=UINT32_MAX-n &&
           oasis_uyvy_band(dst,capacity,2,&addr,&bytes) &&
           (src+n<=dst || dst+capacity<=src);
}

/* Called only after ownership and cache policy have been established.
 * Keep the producer state outside both frame mappings. The final barrier
 * still covers all three bands after the last store, never just one row. */
static inline int oasis_render96(OasisProducer *s, uint32_t src, uint32_t n,
                                  uint32_t dst, uint32_t capacity, uint32_t expected)
{
    const uintptr_t state=(uintptr_t)s;
    if (!s || state%4 || state>UINT32_MAX-sizeof(*s) ||
        !oasis_frame96(src,n,dst,capacity) ||
        !(state+sizeof(*s)<=src || state>=src+n) ||
        !(state+sizeof(*s)<=dst || state>=dst+capacity) ||
        oasis_l2wiwc || !oasis_before_render(s,dst,capacity,expected)) return 0;
    for (unsigned i=0;i<3;++i) {
        uint32_t addr,bytes;
        if (!oasis_uyvy_band(dst,capacity,i,&addr,&bytes) || !oasis_producer_policy() || oasis_l2wiwc) {
            s->base=1;
            return 0;
        }
        for (unsigned j=0;j<80;++j) {
            unsigned pair=i*80+j;
            const uint8_t *u=(const uint8_t *)(uintptr_t)(src+OASIS_Y96+pair*400);
            oasis_rows96((const uint8_t *)(uintptr_t)(src+pair*1600),u,u+OASIS_Y96/4,
                         (uint8_t *)(uintptr_t)(addr+j*3200));
        }
    }
    return oasis_after_render(s);
}
#endif
