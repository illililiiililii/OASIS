/* C64x+ producer-side post-decode conversion. No device binding or submission.
 * Input is an exclusively held, coherent 800x480 planar I420 frame. The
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

/* Only the active window may be displaced within an aligned decoder
 * allocation. LDNW reads exactly the four addressed bytes. Never round
 * the source down or read an extra word beyond the last active pixel. */
static inline uint32_t oasis_sample97(const uint8_t *p, unsigned displaced)
{
#if defined(_TMS320C6X)
    if (displaced) return _mem4_const(p);
#else
    (void)displaced;
#endif
    return oasis_read96(p);
}

#if defined(OASIS_PACK101_LUMA) && !defined(OASIS_PACK100_ALIGNED)
#error Luma grouping requires the aligned tile producer
#endif
#ifdef OASIS_PACK100_ALIGNED
/* An aligned 16-column tile fits six double-word reads. Check each
 * row pair separately since U/V strides can alternate mod 8. Never
 * widen a cropped or padded row beyond the 800 active pixels. */
static inline uint64_t oasis_double100(const uint8_t *p)
{
#if defined(_TMS320C6X)
    return (uint64_t)_amem8_const(p);
#else
    return oasis_read96(p)|((uint64_t)oasis_read96(p+4)<<32);
#endif
}

#ifdef OASIS_PACK138_WINDOW
/* C64x+ LDNDW reads exactly the requested eight active bytes. No aligned
 * prefix, overread at the row end, or access to device/overlay memory.
 * Only the off-alignment path uses this instruction. */
static inline uint64_t oasis_unaligned138(const uint8_t *p)
{
#if defined(_TMS320C6X)
    return (uint64_t)_mem8_const(p);
#else
    return oasis_read96(p)|((uint64_t)oasis_read96(p+4)<<32);
#endif
}

static inline uint64_t oasis_window138(const uint8_t *p)
{
    return ((uintptr_t)p&7u) ? oasis_unaligned138(p) : oasis_double100(p);
}
#endif

static inline void oasis_tile100(uint8_t *d, const uint8_t *y, uint32_t pitch,
                                 uint32_t a, uint32_t b)
{
    const uint32_t uv0=oasis_lo96(a)|(oasis_lo96(b)<<8);
    const uint32_t uv1=oasis_hi96(a)|(oasis_hi96(b)<<8);
#ifdef OASIS_PACK138_WINDOW
    const uint64_t top=oasis_window138(y), bottom=oasis_window138(y+pitch);
#else
    const uint64_t top=oasis_double100(y), bottom=oasis_double100(y+pitch);
#endif
    oasis_pixels96(d,(uint32_t)top,uv0);
    oasis_pixels96(d+8,(uint32_t)(top>>32),uv1);
    oasis_pixels96(d+1600,(uint32_t)bottom,uv0);
    oasis_pixels96(d+1608,(uint32_t)(bottom>>32),uv1);
}
#endif

#if defined(OASIS_PACK138_WINDOW) && !defined(OASIS_PACK124_CHROMA)
#error Window loads require the checked chroma and luma producer
#endif
#if defined(OASIS_PACK124_CHROMA) && !defined(OASIS_PACK101_LUMA)
#error Chroma grouping requires both earlier tile paths
#endif

static inline void oasis_tile32_124(uint8_t *d,const uint8_t *y,uint32_t pitch,
                                    unsigned shifted,uint32_t a,uint32_t b)
{
    const uint32_t uv0=oasis_lo96(a)|(oasis_lo96(b)<<8);
    const uint32_t uv1=oasis_hi96(a)|(oasis_hi96(b)<<8);
    oasis_pixels96(d,     oasis_sample97(y,shifted),        uv0);
    oasis_pixels96(d+8,   oasis_sample97(y+4,shifted),      uv1);
    oasis_pixels96(d+1600,oasis_sample97(y+pitch,shifted),  uv0);
    oasis_pixels96(d+1608,oasis_sample97(y+pitch+4,shifted),uv1);
}

#if defined(OASIS_PACK148_RETIRE) && !defined(OASIS_PACK138_WINDOW)
#error Short retirement uses the checked active window reader
#endif
#ifdef OASIS_PACK138_WINDOW
static inline void oasis_span148(const uint8_t *restrict y,const uint8_t *restrict u,
                                 const uint8_t *restrict v,uint8_t *restrict d,
                                 uint32_t pitch, unsigned columns)
{
    for (unsigned x=0;x<columns;x+=16) {
        const uint64_t a=oasis_window138(u+x/2), b=oasis_window138(v+x/2);
        oasis_tile100(d+x*2,y+x,pitch,(uint32_t)a,(uint32_t)b);
        oasis_tile100(d+x*2+16,y+x+8,pitch,(uint32_t)(a>>32),(uint32_t)(b>>32));
    }
}
#endif

/* Two luma rows share four U and four V samples per eight columns.
 * No intermediate NV12 or RGB allocation. The destination begins on
 * a cache-line boundary and is written in aligned double words. */
static inline void oasis_rows96(const uint8_t *restrict y, const uint8_t *restrict u,
                                 const uint8_t *restrict v, uint8_t *restrict d, uint32_t pitch,
                                 unsigned shifted)
{
#ifdef OASIS_PACK138_WINDOW
    (void)shifted;
    oasis_span148(y,u,v,d,pitch,800);
#else
#ifdef OASIS_PACK100_ALIGNED
    if (!(((uintptr_t)y|(uintptr_t)u|(uintptr_t)v|pitch)&7u)) {
        for (unsigned x=0;x<800;x+=16) {
            const uint64_t a=oasis_double100(u+x/2), b=oasis_double100(v+x/2);
            oasis_tile100(d+x*2,y+x,pitch,(uint32_t)a,(uint32_t)b);
            oasis_tile100(d+x*2+16,y+x+8,pitch,(uint32_t)(a>>32),(uint32_t)(b>>32));
        }
        return;
    }
#ifdef OASIS_PACK101_LUMA
    /* Cropped chroma or a different chroma stride need not narrow both
     * aligned Y rows. Select once per row pair, not per output pixel. */
    if (!(((uintptr_t)y|pitch)&7u)) {
        for (unsigned x=0;x<800;x+=8) {
            uint32_t a=oasis_sample97(u+x/2,shifted), b=oasis_sample97(v+x/2,shifted);
            oasis_tile100(d+x*2,y+x,pitch,a,b);
        }
        return;
    }
#ifdef OASIS_PACK124_CHROMA
    /* Both chroma planes can be aligned even when Y pitch is 4 mod 8.
     * Recheck every row pair. No widened Y load, prefix or tail read. */
    if (!(((uintptr_t)u|(uintptr_t)v)&7u)) {
        for (unsigned x=0;x<800;x+=16) {
            const uint64_t a=oasis_double100(u+x/2), b=oasis_double100(v+x/2);
            oasis_tile32_124(d+x*2,y+x,pitch,shifted,(uint32_t)a,(uint32_t)b);
            oasis_tile32_124(d+x*2+16,y+x+8,pitch,shifted,(uint32_t)(a>>32),(uint32_t)(b>>32));
        }
        return;
    }
#endif
#endif
#endif
    for (unsigned x=0;x<800;x+=8) {
        uint32_t a=oasis_sample97(u+x/2,shifted), b=oasis_sample97(v+x/2,shifted);
        oasis_tile32_124(d+x*2,y+x,pitch,shifted,a,b);
    }
#endif
}

static inline int oasis_frame96(uint32_t src,uint32_t n,uint32_t dst,uint32_t capacity)
{
    uint32_t addr,bytes;
    return src && !(src&3u) && n==OASIS_I42096 && src<=UINT32_MAX-n &&
           oasis_uyvy_band(dst,capacity,2,&addr,&bytes) &&
           (src+n<=dst || dst+capacity<=src);
}

/* A trusted decoder adapter must establish format, dimensions, coherency,
 * access rights and lifetime. These are DSP addresses of active row zero,
 * available bytes from that address and independent byte strides. No values
 * come from the USB stream. Disjoint extents include any declared padding. */
typedef struct { uint32_t base, bytes, pitch; } OasisPlane96;

static inline int oasis_plane96(OasisPlane96 p, uint32_t width, uint32_t rows)
{
    return rows>1 && width && p.base && !(p.base&3u) && !(p.pitch&3u) &&
           p.pitch>=width && p.bytes>=width && p.base<=UINT32_MAX-p.bytes &&
           (uint64_t)(rows-1)*p.pitch+width<=p.bytes;
}

static inline int oasis_separate96(OasisPlane96 a, OasisPlane96 b)
{
    return a.base+a.bytes<=b.base || b.base+b.bytes<=a.base;
}

/* Dimensions are luma pixels of the verified decoded surface. Only
 * an even-origin, native 800x480 view is supported. No rescaling. */
typedef struct { uint32_t width, height, left, top; } OasisWindow97;

/* No repack into a temporary frame. Pass the plane descriptors by value so
 * output writes cannot change row strides or redirect later loads. */
static inline int oasis_convert_groups99(OasisProducer *s, OasisPlane96 y, OasisPlane96 u,
                                  OasisPlane96 v, uint32_t dst, uint32_t capacity,
                                  uint32_t expected, const volatile uint32_t *generation,
                                  uint32_t serial, OasisWindow97 view, unsigned urgent)
{
    const uintptr_t state=(uintptr_t)s;
    const OasisPlane96 owner={(uint32_t)state,sizeof(*s),0}, out={dst,capacity,0};
    uint32_t addr,bytes;
    if (urgent>1 || (urgent && !generation) || !s || state%4 || state>UINT32_MAX-sizeof(*s) ||
        !oasis_uyvy_band(dst,capacity,2,&addr,&bytes) ||
        ((view.width|view.height|view.left|view.top)&1u) ||
        view.width<800 || view.height<480 ||
        view.left>view.width-800 || view.top>view.height-480 ||
        (!generation && (view.width!=800 || view.height!=480)) ||
        !oasis_plane96(y,view.width,view.height) ||
        !oasis_plane96(u,view.width/2,view.height/2) ||
        !oasis_plane96(v,view.width/2,view.height/2) ||
        !oasis_separate96(y,u) || !oasis_separate96(y,v) || !oasis_separate96(u,v) ||
        !oasis_separate96(owner,out) || !oasis_separate96(owner,y) ||
        !oasis_separate96(owner,u) || !oasis_separate96(owner,v) ||
        !oasis_separate96(out,y) || !oasis_separate96(out,u) || !oasis_separate96(out,v) ||
        oasis_l2wiwc) return 0;
    if (generation) {
        const uintptr_t token=(uintptr_t)generation;
        const OasisPlane96 g={(uint32_t)token,sizeof(*generation),0};
        if (!serial || token%4 || token>UINT32_MAX-sizeof(*generation) ||
            !oasis_separate96(g,owner) || !oasis_separate96(g,out) ||
            !oasis_separate96(g,y) || !oasis_separate96(g,u) || !oasis_separate96(g,v) ||
            *generation!=serial) return 0;
    } else if (serial) return 0;
    /* The full allocation checks above cover both unused borders and
     * strides. Offset only after checking the owner and token against them. */
    y.base+=view.top*y.pitch+view.left;
    u.base+=(view.top/2)*u.pitch+view.left/2;
    v.base+=(view.top/2)*v.pitch+view.left/2;
    if (!oasis_before_render(s,dst,capacity,expected)) return 0;
    for (unsigned i=0;i<3;++i) {
        if (!oasis_uyvy_band(dst,capacity,i,&addr,&bytes) || !oasis_producer_policy() || oasis_l2wiwc) {
            s->base=1;
            return 0;
        }
        const unsigned step=urgent ? 1 : (generation ? 8 : 80);
        for (unsigned group=0;group<80;group+=step) {
            /* Check every two rows for a preemptible display lease,
             * otherwise retain the original polling interval. The span remains
             * exclusively held until the normal write-back finishes.
             * Keep cache failure poisoned even when the frame is stale. */
            if (generation && *generation!=serial) {
                (void)oasis_after_render(s);
                return 0;
            }
            for (unsigned j=group;j<group+step;++j) {
                unsigned pair=i*80+j;
#ifdef OASIS_PACK148_RETIRE
                if (urgent) {
                    /* The outer group check covers the first 160 columns.
                     * Keep the two rows at their original 1600-byte pitch.
                     * A stale destination is still returned as a whole. */
                    for (unsigned x=0;x<800;x+=160) {
                        if (x && *generation!=serial) {
                            (void)oasis_after_render(s);
                            return 0;
                        }
                        oasis_span148((const uint8_t *)(uintptr_t)(y.base+pair*2*y.pitch+x),
                                      (const uint8_t *)(uintptr_t)(u.base+pair*u.pitch+x/2),
                                      (const uint8_t *)(uintptr_t)(v.base+pair*v.pitch+x/2),
                                      (uint8_t *)(uintptr_t)(addr+j*3200+2*x),y.pitch,160);
                    }
                    continue;
                }
#endif
                oasis_rows96((const uint8_t *)(uintptr_t)(y.base+pair*2*y.pitch),
                             (const uint8_t *)(uintptr_t)(u.base+pair*u.pitch),
                             (const uint8_t *)(uintptr_t)(v.base+pair*v.pitch),
                             (uint8_t *)(uintptr_t)(addr+j*3200),y.pitch,view.left&7u);
            }
        }
    }
    return oasis_after_render(s) && (!generation || *generation==serial);
}

static inline int oasis_convert_window97(OasisProducer *s, OasisPlane96 y, OasisPlane96 u,
                                  OasisPlane96 v, uint32_t dst, uint32_t capacity,
                                  uint32_t expected, const volatile uint32_t *generation,
                                  uint32_t serial, OasisWindow97 view)
{
    return oasis_convert_groups99(s,y,u,v,dst,capacity,expected,generation,serial,view,0);
}

/* A local display supervisor may request shorter retirement latency when
 * camera preemption is possible. No access to vehicle state here. The
 * generation contract, write-back and final lease check remain mandatory. */
static inline int oasis_render_preemptible99(OasisProducer *s, OasisPlane96 y, OasisPlane96 u,
                                  OasisPlane96 v, uint32_t dst, uint32_t capacity,
                                  uint32_t expected, const volatile uint32_t *generation,
                                  uint32_t serial, OasisWindow97 view)
{
    return oasis_convert_groups99(s,y,u,v,dst,capacity,expected,generation,serial,view,1);
}

static inline int oasis_convert96(OasisProducer *s, OasisPlane96 y, OasisPlane96 u,
                                  OasisPlane96 v, uint32_t dst, uint32_t capacity,
                                  uint32_t expected, const volatile uint32_t *generation,
                                  uint32_t serial)
{
    const OasisWindow97 entire={800,480,0,0};
    return oasis_convert_window97(s,y,u,v,dst,capacity,expected,generation,serial,entire);
}

/* A local supervisor may retire a frame by changing one aligned DSP-private
 * word. The word must be coherent, readable for the whole call and never
 * recycled within a request. Not a shared ARM mailbox or an ownership fence.
 * The caller still rechecks its presentation lease before publication.
 * Zero never authorizes display. A poisoned producer stays quarantined. */
static inline int oasis_render_current96(OasisProducer *s, OasisPlane96 y, OasisPlane96 u,
                                         OasisPlane96 v, uint32_t dst, uint32_t capacity,
                                         uint32_t expected, const volatile uint32_t *generation,
                                         uint32_t serial)
{
    return generation && serial &&
           oasis_convert96(s,y,u,v,dst,capacity,expected,generation,serial);
}

static inline int oasis_render_planes96(OasisProducer *s, OasisPlane96 y, OasisPlane96 u,
                                        OasisPlane96 v, uint32_t dst, uint32_t capacity,
                                        uint32_t expected)
{
    return oasis_convert96(s,y,u,v,dst,capacity,expected,0,0);
}

static inline int oasis_render96(OasisProducer *s, uint32_t src, uint32_t n,
                                  uint32_t dst, uint32_t capacity, uint32_t expected)
{
    if (!oasis_frame96(src,n,dst,capacity)) return 0;
    const OasisPlane96 y={src,OASIS_Y96,800}, u={src+OASIS_Y96,OASIS_Y96/4,400},
                       v={src+OASIS_Y96+OASIS_Y96/4,OASIS_Y96/4,400};
    return oasis_render_planes96(s,y,u,v,dst,capacity,expected);
}
#endif
